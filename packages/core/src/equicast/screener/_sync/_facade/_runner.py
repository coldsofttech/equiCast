"""Running a refresh safely, one at a time."""

from __future__ import annotations

from equicast.screener._sync._facade._steps import _Steps


class _Runner(_Steps):
    """Running a refresh safely, one at a time."""

    def pause(self) -> None:
        """Hold the refresh's requests back, after the one in flight, until ``resume`` is called.

        Calls add up: the refresh carries on only once every ``pause`` has had its ``resume``.
        Nothing is cancelled and no work is lost; stopping the refresh still ends the wait.
        """
        self._pause.hold()

    def resume(self) -> None:
        """Let go of one ``pause``; the refresh carries on once none is left."""
        self._pause.release()

    def _begin(self, *, lookups_only: bool = False) -> bool:
        with self._lock:
            if self._state == "running":
                return False
            self._state = "running"
            self._done = self._total = 0
            self._error = ""
            self._limited = False
            self._phase = "profiles" if lookups_only else "prices"
        self._pause.reset()
        return True

    def _run(self, force: bool, lookups_only: bool = False) -> bool:
        from equicast.screener._sync._download_slot import _DOWNLOAD_SLOT

        self._stopping = False
        self._stop.clear()
        if not _DOWNLOAD_SLOT.acquire(self._stop):
            self._finish("idle", "")
            return False
        try:
            return self._run_slotted(force, lookups_only)
        finally:
            # Whatever way the refresh ended, leave the write-ahead log empty.
            self._store.checkpoint()
            _DOWNLOAD_SLOT.release()

    def _run_slotted(self, force: bool, lookups_only: bool = False) -> bool:
        while True:
            self._store._ensure()
            self._generation = self._store._generation
            outcome = self._attempt(force, lookups_only)
            lookups_only = False
            if outcome is not None:
                return outcome
            self._restart_from_prices()

    def _attempt(self, force: bool, lookups_only: bool = False) -> bool | None:
        """Refresh once; return ``None`` if the file was deleted, so it must start over."""
        from equicast.errors import MarketDataError, RateLimitError
        from equicast.errors._screener import ScreenerDatabaseError
        from equicast.screener._logs import _logger

        try:
            try:
                finished = self._look_up(force) if lookups_only else self._refresh(force)
            finally:
                self._remember_speed()
        except RateLimitError:
            _logger.warning(
                "refresh stopped in phase %s: Yahoo Finance is limiting requests", self._phase
            )
            self._finish("failed", "Yahoo Finance is limiting requests", limited=True)
            return False
        except MarketDataError as exc:
            _logger.exception("refresh failed in phase %s", self._phase)
            self._finish("failed", str(exc))
            return False
        except Exception as exc:
            if isinstance(exc, ScreenerDatabaseError) and self._file_recreated():
                _logger.warning("cache.db was deleted during phase %s, starting over", self._phase)
                return None
            _logger.exception("refresh crashed in phase %s", self._phase)
            self._finish("failed", "the data could not be refreshed")
            raise
        if not finished and self._file_recreated():
            _logger.warning("cache.db was deleted during phase %s, starting over", self._phase)
            return None
        self._finish("idle", "")
        return finished

    def _restart_from_prices(self) -> None:
        """Forget this attempt's progress, as the data it was building is gone."""
        with self._lock:
            self._phase = "prices"
            self._done = self._total = 0
            self._lookups_began = None
            self._error = ""
            self._limited = False
        self._stop.clear()
        self._pause.reset()
