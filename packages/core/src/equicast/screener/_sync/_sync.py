"""Keeps the Screener's local data up to date: on launch when it is due, and on request."""

from __future__ import annotations

from typing import TYPE_CHECKING

from equicast.screener._sync._facade._runner import _Runner

if TYPE_CHECKING:
    from collections.abc import Sequence

    from equicast.screener._models import SyncStatus


class ScreenerSync(_Runner):
    """Fetch the figures for every known security, a batch at a time, in the background.

    A refresh adds new securities to the store, then fetches those with no figures or old ones,
    saving after every batch so it can stop at any time and carry on later. It never runs twice at
    once. When it runs on its own is the refresh mode: ``daily`` once on the first start of each
    day, ``weekly`` once a week, or ``manual`` only when asked.
    """

    @property
    def refresh_mode(self) -> str:
        """Return when the data refreshes on its own: ``daily``, ``weekly`` or ``manual``."""
        return self._schedule.refresh_mode

    def set_refresh_mode(self, mode: str) -> None:
        """Choose when the data refreshes on its own.

        Raises:
            InvalidRefreshModeError: If the mode is not one of ``daily``, ``weekly`` or ``manual``.
        """
        self._schedule.set_refresh_mode(mode)

    @property
    def threads(self) -> int:
        """Return how many requests to the vendor run at once; 0 is one after another."""
        return self._schedule.threads

    def set_threads(self, count: int) -> None:
        """Choose how many requests to the vendor run at once.

        Raises:
            InvalidThreadsError: If the count is below 0 or above the number of processors.
        """
        self._schedule.set_threads(count)

    def last_completed(self) -> float | None:
        """Return when a refresh last finished, or ``None`` if none has."""
        return self._schedule.last_completed()

    def is_due(self) -> bool:
        """Return whether a refresh should run now, given the refresh mode and the last one."""
        return self._schedule.is_due()

    def status(self) -> SyncStatus:
        """Return where the current or latest refresh stands."""
        import math

        from equicast.screener._models import SyncStatus
        from equicast.screener._sync._helpers import _max_threads

        _, ready = self._store._counts()
        resume_in = math.ceil(self._pause.resume_in())
        with self._lock:
            return SyncStatus(
                state=self._state,
                done=self._done,
                total=self._total,
                last_completed=self.last_completed(),
                refresh_mode=self.refresh_mode,
                ready=ready,
                error=self._error,
                rate_limited=self._limited,
                resume_in=resume_in,
                phase="waiting" if resume_in else self._phase,
                threads=self.threads,
                max_threads=_max_threads(),
                growth=self._store._growth_count(),
            )

    def lookup_speed(self) -> float | None:
        """Return how many securities per second the second step looks up, as last measured.

        This is the speed of the running step once it has done enough to tell, else the one
        the last step ended with; ``None`` if neither is known.
        """
        measured = self._measured_speed()
        if measured is not None:
            return measured
        stored = self._store._get_meta("lookup_speed")
        return float(stored) if stored else None

    def start(self, *, force: bool = False, lookups_only: bool = False) -> bool:
        """Refresh in a background thread; return ``False`` if one is already running.

        With ``lookups_only`` the first step (prices) is skipped and only the second runs.
        """
        import threading

        if not self._begin(lookups_only=lookups_only):
            return False
        self._thread = threading.Thread(
            target=self._run, args=(force, lookups_only), name="screener-sync", daemon=True
        )
        self._thread.start()
        return True

    def look_up(self, symbols: Sequence[str]) -> None:
        """Fetch the chart and growth of these symbols in the background, whatever the scope.

        Only securities that already have figures, and whose chart is missing or old, are
        looked up. A newly followed symbol need not wait for the next refresh.
        """
        import threading

        with self._lock:
            wanted = tuple(s for s in dict.fromkeys(symbols) if s not in self._looking)
            self._looking.update(wanted)
        if wanted:
            threading.Thread(
                target=self._look_up_symbols,
                args=(wanted,),
                name="screener-look-up",
                daemon=True,
            ).start()

    def _look_up_symbols(self, symbols: tuple[str, ...]) -> None:
        from equicast.screener._logs import _logger
        from equicast.screener._models import Scope, ScopeRule
        from equicast.screener._sync._facade._steps import _Halt
        from equicast.screener._sync._profiles import _look_up_details

        try:
            current = self._scope() if self._scope else None
            _look_up_details(
                store=self._store,
                website=self._website,
                history=self._history,
                fund_facts=self._fund_facts,
                growth=self._growth,
                clock=self._clock,
                stop=_Halt(self),
                pause=self._pause,
                workers=0,
                begin=lambda total, done: None,
                advance=lambda: None,
                scope=Scope(
                    rules=(ScopeRule("tickers", symbols),),
                    growth_years=current.growth_years if current else 1,
                ),
            )
        except Exception:
            _logger.warning("could not look up %d symbols", len(symbols), exc_info=True)
        finally:
            with self._lock:
                self._looking.difference_update(symbols)

    def start_if_due(self) -> bool:
        """Refresh in the background if the refresh mode says it is time."""
        return self.is_due() and self.start()

    def restart_if_recreated(self) -> bool:
        """Refresh again if the store's file was deleted and made afresh; return whether it began.

        The data is gone, so the refresh mode decides as for a first download.
        """
        return self._store._take_recreated() and self.start_if_due()

    def stop(self, *, wait: float | None = None) -> None:
        """Ask a running refresh to stop after the batch it is on.

        With ``wait``, also wait up to that many seconds for its thread to finish. A request
        already in flight may complete, but nothing new starts.
        """
        import threading

        self._stopping = True
        self._stop.set()
        thread = self._thread
        if wait is not None and thread is not None and thread is not threading.current_thread():
            thread.join(wait)

    def checkpoint(self) -> None:
        """Empty the store's write-ahead log, as the app does when it closes."""
        self._store.checkpoint()

    def run(self, *, force: bool = False) -> bool:
        """Refresh now, and return whether it finished; ``False`` if one is already running."""
        return self._begin() and self._run(force)
