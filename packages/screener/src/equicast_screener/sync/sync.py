"""Keeps the Screener's local data up to date: on launch when it is due, and on request."""

from __future__ import annotations

from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from collections.abc import Callable, Iterable

    from equicast_market import FundFacts, PriceBar, Snapshot

    from equicast_screener.models import Listing, Scope, SyncStatus
    from equicast_screener.store import ScreenerStore


class ScreenerSync:
    """Fetch the figures for every known security, a batch at a time, in the background.

    A refresh adds new securities to the store, then fetches those with no figures or old ones,
    saving after every batch so it can stop at any time and carry on later. It never runs twice at
    once. When it runs on its own is the refresh mode: ``daily`` once on the first start of each
    day, ``weekly`` once a week, or ``manual`` only when asked.
    """

    def __init__(
        self,
        store: ScreenerStore,
        snapshots: Callable[[list[str]], list[Snapshot]],
        listings: Callable[[], Iterable[Listing]] | None = None,
        clock: Callable[[], float] | None = None,
        website: Callable[[str], str] | None = None,
        history: Callable[[str, int], list[PriceBar]] | None = None,
        scope: Callable[[], Scope] | None = None,
        fund_facts: Callable[[str], FundFacts] | None = None,
    ) -> None:
        import threading
        import time

        from equicast_screener.sync.helpers import all_listings
        from equicast_screener.sync.pause import RateLimitPause
        from equicast_screener.sync.schedule import Schedule

        clock = clock or time.time
        self._store = store
        self._snapshots = snapshots
        self._website = website
        self._history = history
        self._fund_facts = fund_facts
        self._scope = scope
        self._listings = listings or all_listings
        self._clock = clock
        self._lock = threading.Lock()
        self._stop = threading.Event()
        self._thread: threading.Thread | None = None
        self._stopping = False
        self._generation = 0
        self._pause = RateLimitPause(self._stop, clock)
        self._schedule = Schedule(
            store,
            clock,
            has_lookups=website is not None or history is not None or fund_facts is not None,
        )
        self._state = "idle"
        self._done = 0
        self._total = 0
        self._error = ""
        self._limited = False
        self._phase = "prices"
        self._lookups_began: tuple[float, int] | None = None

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

        from equicast_screener.models import SyncStatus
        from equicast_screener.sync.helpers import max_threads

        _, ready = self._store.counts()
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
                max_threads=max_threads(),
                growth=self._store.growth_count(),
            )

    def lookup_speed(self) -> float | None:
        """Return how many securities per second the second step looks up, as last measured.

        This is the speed of the running step once it has done enough to tell, else the one
        the last step ended with; ``None`` if neither is known.
        """
        measured = self._measured_speed()
        if measured is not None:
            return measured
        stored = self._store.get_meta("lookup_speed")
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

    def start_if_due(self) -> bool:
        """Refresh in the background if the refresh mode says it is time."""
        return self.is_due() and self.start()

    def restart_if_recreated(self) -> bool:
        """Refresh again if the store's file was deleted and made afresh; return whether it began.

        The data is gone, so the refresh mode decides as for a first download.
        """
        return self._store.take_recreated() and self.start_if_due()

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
        from equicast_screener.sync.download_slot import DOWNLOAD_SLOT

        self._stopping = False
        self._stop.clear()
        if not DOWNLOAD_SLOT.acquire(self._stop):
            self._finish("idle", "")
            return False
        try:
            return self._run_slotted(force, lookups_only)
        finally:
            # Whatever way the refresh ended, leave the write-ahead log empty.
            self._store.checkpoint()
            DOWNLOAD_SLOT.release()

    def _run_slotted(self, force: bool, lookups_only: bool = False) -> bool:
        while True:
            self._store.ensure()
            self._generation = self._store.generation
            outcome = self._attempt(force, lookups_only)
            lookups_only = False
            if outcome is not None:
                return outcome
            self._restart_from_prices()

    def _attempt(self, force: bool, lookups_only: bool = False) -> bool | None:
        """Refresh once; return ``None`` if the file was deleted, so it must start over."""
        from equicast_market import MarketDataError, RateLimitError

        from equicast_screener.errors import ScreenerDatabaseError
        from equicast_screener.logs import logger

        try:
            try:
                finished = self._look_up(force) if lookups_only else self._refresh(force)
            finally:
                self._remember_speed()
        except RateLimitError:
            logger.warning(
                "refresh stopped in phase %s: Yahoo Finance is limiting requests", self._phase
            )
            self._finish("failed", "Yahoo Finance is limiting requests", limited=True)
            return False
        except MarketDataError as exc:
            logger.exception("refresh failed in phase %s", self._phase)
            self._finish("failed", str(exc))
            return False
        except Exception as exc:
            if isinstance(exc, ScreenerDatabaseError) and self._file_recreated():
                logger.warning("cache.db was deleted during phase %s, starting over", self._phase)
                return None
            logger.exception("refresh crashed in phase %s", self._phase)
            self._finish("failed", "the data could not be refreshed")
            raise
        if not finished and self._file_recreated():
            logger.warning("cache.db was deleted during phase %s, starting over", self._phase)
            return None
        self._finish("idle", "")
        return finished

    def _file_recreated(self) -> bool:
        """Return whether the file was deleted since this attempt began (and nobody stopped it)."""
        self._store.ensure()
        return not self._stopping and self._store.generation != self._generation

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

    def _halted(self) -> bool:
        """Return whether the refresh must end: it was stopped or its file was deleted."""
        if self._stop.is_set():
            return True
        if self._file_recreated():
            # Wake the lookup threads too, so none carries on with data for the old file.
            self._stop.set()
            return True
        return False

    def _remember_speed(self) -> None:
        speed = self._measured_speed()
        if speed is not None:
            self._store.set_meta("lookup_speed", f"{speed:.4f}")
        with self._lock:
            self._lookups_began = None

    def _measured_speed(self) -> float | None:
        from equicast_screener.sync.settings import MIN_MEASURED_LOOKUPS

        with self._lock:
            began = self._lookups_began
            done = self._done
        if began is None:
            return None
        started, base = began
        looked_up, elapsed = done - base, self._clock() - started
        if looked_up < MIN_MEASURED_LOOKUPS or elapsed <= 0:
            return None
        return looked_up / elapsed

    def _finish(self, state: str, error: str, *, limited: bool = False) -> None:
        with self._lock:
            self._state = state
            self._error = error
            self._limited = limited

    def _refresh(self, force: bool) -> bool:
        from contextlib import closing

        from equicast_screener.sync.fetching import fetch_each
        from equicast_screener.sync.settings import (
            BATCH_SIZE,
            DAY,
            FUNDAMENTALS_FRESH_DAYS,
            HOUR,
            PROFILE_FRESH_DAYS,
            RETRY_UNKNOWN_DAYS,
            ROW_FRESH_HOURS,
        )

        self._store.sync_listings(self._listings())
        now = self._clock()
        fresh_before = now + 1 if force else now - ROW_FRESH_HOURS * HOUR
        retry_before = now + 1 if force else now - RETRY_UNKNOWN_DAYS * DAY
        fundamentals_before = now + 1 if force else now - FUNDAMENTALS_FRESH_DAYS * DAY
        identity_before = now + 1 if force else now - PROFILE_FRESH_DAYS * DAY
        due = self._store.due(fresh_before, retry_before)
        with self._lock:
            self._total = len(due)
        rates = self._rates(self._store.currencies())
        batches = [due[start : start + BATCH_SIZE] for start in range(0, len(due), BATCH_SIZE)]
        with closing(fetch_each(self._load_snapshots, batches, self.threads)) as results:
            for batch, snapshots in results:
                if self._halted():
                    return False
                self._store.apply(
                    batch, snapshots, rates, self._clock(), fundamentals_before, identity_before
                )
                with self._lock:
                    self._done += len(batch)
        if self._halted():
            return False
        missing = self._store.unconverted_currencies() - rates.keys()
        if missing:
            rates.update(self._rates(missing))
        self._store.convert_missing(rates)
        self._store.mark_primary(rates)
        self._schedule.mark_completed()
        return self._look_up(force)

    def _look_up(self, force: bool) -> bool:
        """Run the second step: each security in scope gets its website, growth and chart."""
        from equicast_screener.sync.profiles import look_up_details

        return look_up_details(
            store=self._store,
            website=self._website,
            history=self._history,
            fund_facts=self._fund_facts,
            clock=self._clock,
            stop=_Halt(self),
            pause=self._pause,
            workers=self.threads,
            begin=self._begin_profiles,
            scope=self._scope() if self._scope else None,
            advance=self._advance,
            force=force,
        )

    def _begin_profiles(self, total: int, done: int) -> None:
        with self._lock:
            self._phase = "profiles"
            self._total = total
            self._done = done
            self._lookups_began = (self._clock(), done)

    def _advance(self) -> None:
        with self._lock:
            self._done += 1

    def _load_snapshots(self, symbols: list[str]) -> list[Snapshot]:
        return self._pause.retrying(lambda: self._snapshots(symbols))

    def _rates(self, currencies: Iterable[str]) -> dict[str, float]:
        """Return the US dollars one unit of each currency is worth, as far as the vendor knows."""
        from equicast_screener.currencies import DOLLAR, major_unit, rate_symbol
        from equicast_screener.sync.settings import BATCH_SIZE

        wanted = {currency for currency in currencies if currency}
        rates = {currency: 1.0 for currency in wanted if major_unit(currency) == DOLLAR}
        rates[DOLLAR] = 1.0
        symbols = sorted({rate_symbol(currency) for currency in wanted} - {rate_symbol(DOLLAR)})
        quoted: dict[str, float] = {}
        for start in range(0, len(symbols), BATCH_SIZE):
            for snapshot in self._load_snapshots(symbols[start : start + BATCH_SIZE]):
                if snapshot.price:
                    quoted[snapshot.symbol.upper()] = snapshot.price
        for currency in wanted:
            rate = quoted.get(rate_symbol(currency).upper())
            if rate is not None:
                rates[currency] = rate
        return rates


class _Halt:
    """Tells the lookup step to end when the refresh was stopped or its file was deleted."""

    def __init__(self, sync: ScreenerSync) -> None:
        self._sync = sync

    def is_set(self) -> bool:
        return self._sync._halted()
