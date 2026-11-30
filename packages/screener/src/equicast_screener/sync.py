"""Keeps the Screener's local data up to date: on launch when it is due, and on request."""

import math
import os
import threading
import time
from collections.abc import Callable, Iterable, Iterator
from concurrent.futures import ThreadPoolExecutor, as_completed
from contextlib import closing
from datetime import datetime, timedelta

from equicast_metrics import cagr

from equicast_market import MarketDataError, PriceBar, RateLimitError, Snapshot
from equicast_screener.config import settings
from equicast_screener.currencies import DOLLAR, major_unit, rate_symbol
from equicast_screener.errors import ScreenerError
from equicast_screener.models import Listing, Lookup, SyncStatus
from equicast_screener.store import ScreenerStore

_SETTINGS = settings()
BATCH_SIZE: int = _SETTINGS["batch_size"]
ROW_FRESH_HOURS: int = _SETTINGS["row_fresh_hours"]
RETRY_UNKNOWN_DAYS: int = _SETTINGS["retry_unknown_days"]
MAX_LOOKUP_FAILURES: int = _SETTINGS["lookup_max_failures"]
LOOKUP_CHUNK: int = _SETTINGS["lookup_chunk"]
FUNDAMENTALS_FRESH_DAYS: int = _SETTINGS["fundamentals_fresh_days"]
CAGR_FRESH_DAYS: int = _SETTINGS["cagr_fresh_days"]
PROFILE_FRESH_DAYS: int = _SETTINGS["profile_fresh_days"]
DEFAULT_MODE: str = _SETTINGS["default_mode"]
DEFAULT_THREADS: int = _SETTINGS["default_threads"]
MODE_DAYS = {"daily": _SETTINGS["daily_days"], "weekly": _SETTINGS["weekly_days"]}
REFRESH_MODES = (*MODE_DAYS, "manual")
MAX_MARKET_CAP_USD: float = _SETTINGS["max_market_cap_usd"]
MAX_PAGE_SIZE: int = _SETTINGS["max_page_size"]
MAX_OFFSET: int = _SETTINGS["max_offset"]

# Seconds to wait before each new try while the vendor is limiting requests.
RATE_LIMIT_WAITS = (10, 30, 60, 120, 300)

_MODE_KEY = "refresh_mode"
_THREADS_KEY = "threads"
_COMPLETED_KEY = "last_completed"
_HOUR = 3600
_DAY = 24 * _HOUR


def max_threads() -> int:
    """Return the most requests that may run at once: one per processor."""
    return os.cpu_count() or 1


def weekly_closes(prices: list[PriceBar]) -> list[float]:
    """Return the last close of each week over the year up to the latest close, oldest first."""
    if not prices:
        return []
    cutoff = prices[-1].day - timedelta(days=365)
    weeks: dict[tuple[int, int], float] = {}
    for bar in prices:
        if bar.day >= cutoff:
            year, week, _ = bar.day.isocalendar()
            weeks[(year, week)] = bar.close
    return list(weeks.values())


def outside_in(due: list[Lookup], size: int = LOOKUP_CHUNK) -> list[Lookup]:
    """Reorder lookups, which come largest market cap first, to go from both ends inwards.

    The ``size`` largest come first, then the ``size`` smallest, then the next largest, and so
    on. Those of no known size go last.
    """
    sized = [item for item in due if item.sized]
    ordered: list[Lookup] = []
    low, high = 0, len(sized)
    while low < high:
        ordered += sized[low : low + size]
        low = min(low + size, high)
        take = min(size, high - low)
        ordered += sized[high - take : high]
        high -= take
    return ordered + [item for item in due if not item.sized]


def _all_listings() -> Iterable[Listing]:
    from equicast_screener.listings.catalog import all_listings

    return all_listings()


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
        listings: Callable[[], Iterable[Listing]] = _all_listings,
        clock: Callable[[], float] = time.time,
        website: Callable[[str], str] | None = None,
        history: Callable[[str], list[PriceBar]] | None = None,
    ) -> None:
        self._store = store
        self._snapshots = snapshots
        self._website = website
        self._history = history
        self._listings = listings
        self._clock = clock
        self._lock = threading.Lock()
        self._stop = threading.Event()
        self._state = "idle"
        self._done = 0
        self._total = 0
        self._error = ""
        self._limited = False
        self._resume_at = 0.0  # requests are held back until then, to stay under the limit
        self._level = 0  # how many pauses in a row, which sets how long the next one is
        self._phase = "prices"

    @property
    def refresh_mode(self) -> str:
        """Return when the data refreshes on its own: ``daily``, ``weekly`` or ``manual``."""
        stored = self._store.get_meta(_MODE_KEY)
        return stored if stored in REFRESH_MODES else DEFAULT_MODE

    def set_refresh_mode(self, mode: str) -> None:
        """Choose when the data refreshes on its own.

        Raises:
            ScreenerError: If the mode is not one of ``daily``, ``weekly`` or ``manual``.
        """
        if mode not in REFRESH_MODES:
            raise ScreenerError(f"refresh mode must be one of: {', '.join(REFRESH_MODES)}")
        self._store.set_meta(_MODE_KEY, mode)

    @property
    def threads(self) -> int:
        """Return how many requests to the vendor run at once; 0 is one after another."""
        stored = self._store.get_meta(_THREADS_KEY)
        value = int(stored) if stored is not None and stored.isdigit() else DEFAULT_THREADS
        return min(value, max_threads())

    def set_threads(self, count: int) -> None:
        """Choose how many requests to the vendor run at once.

        Raises:
            ScreenerError: If the count is below 0 or above the number of processors.
        """
        if not 0 <= count <= max_threads():
            raise ScreenerError(f"threads must be between 0 and {max_threads()}")
        self._store.set_meta(_THREADS_KEY, str(count))

    def last_completed(self) -> float | None:
        """Return when a refresh last finished, or ``None`` if none has."""
        stored = self._store.get_meta(_COMPLETED_KEY)
        return float(stored) if stored else None

    def is_due(self) -> bool:
        """Return whether a refresh should run now, given the refresh mode and the last one."""
        mode = self.refresh_mode
        last = self.last_completed()
        if mode == "manual":
            return False
        if last is None or (
            (self._website is not None or self._history is not None)
            and self._store.has_pending_lookups()
        ):
            return True
        now = self._clock()
        if mode == "daily":
            return datetime.fromtimestamp(last).date() < datetime.fromtimestamp(now).date()
        return bool(now - last >= MODE_DAYS[mode] * _DAY)

    def status(self) -> SyncStatus:
        """Return where the current or latest refresh stands."""
        _, ready = self._store.counts()
        with self._lock:
            resume_in = max(0, math.ceil(self._resume_at - self._clock()))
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
            )

    def start(self, *, force: bool = False) -> bool:
        """Refresh in a background thread; return ``False`` if one is already running."""
        if not self._begin():
            return False
        threading.Thread(target=self._run, args=(force,), name="screener-sync", daemon=True).start()
        return True

    def start_if_due(self) -> bool:
        """Refresh in the background if the refresh mode says it is time."""
        return self.is_due() and self.start()

    def stop(self) -> None:
        """Ask a running refresh to stop after the batch it is on."""
        self._stop.set()

    def run(self, *, force: bool = False) -> bool:
        """Refresh now, and return whether it finished; ``False`` if one is already running."""
        return self._begin() and self._run(force)

    def _begin(self) -> bool:
        with self._lock:
            if self._state == "running":
                return False
            self._state = "running"
            self._done = self._total = 0
            self._error = ""
            self._limited = False
            self._resume_at = 0.0
            self._level = 0
            self._phase = "prices"
        return True

    def _run(self, force: bool) -> bool:
        self._stop.clear()
        try:
            finished = self._refresh(force)
        except RateLimitError:
            self._finish("failed", "Yahoo Finance is limiting requests", limited=True)
            return False
        except MarketDataError as exc:
            self._finish("failed", str(exc))
            return False
        except Exception:
            self._finish("failed", "the data could not be refreshed")
            raise
        self._finish("idle", "")
        return finished

    def _finish(self, state: str, error: str, *, limited: bool = False) -> None:
        with self._lock:
            self._state = state
            self._error = error
            self._limited = limited

    def _refresh(self, force: bool) -> bool:
        self._store.sync_listings(self._listings())
        now = self._clock()
        fresh_before = now + 1 if force else now - ROW_FRESH_HOURS * _HOUR
        retry_before = now + 1 if force else now - RETRY_UNKNOWN_DAYS * _DAY
        fundamentals_before = now + 1 if force else now - FUNDAMENTALS_FRESH_DAYS * _DAY
        identity_before = now + 1 if force else now - PROFILE_FRESH_DAYS * _DAY
        due = self._store.due(fresh_before, retry_before)
        with self._lock:
            self._total = len(due)
        rates = self._rates(self._store.currencies())
        batches = [due[start : start + BATCH_SIZE] for start in range(0, len(due), BATCH_SIZE)]
        with closing(self._fetch_each(self._load_snapshots, batches)) as results:
            for batch, snapshots in results:
                if self._stop.is_set():
                    return False
                self._store.apply(
                    batch, snapshots, rates, self._clock(), fundamentals_before, identity_before
                )
                with self._lock:
                    self._done += len(batch)
        if self._stop.is_set():
            return False
        missing = self._store.unconverted_currencies() - rates.keys()
        if missing:
            rates.update(self._rates(missing))
        self._store.convert_missing(rates)
        self._store.mark_primary(rates)
        self._store.set_meta(_COMPLETED_KEY, str(self._clock()))
        return self._look_up_details(force)

    def _look_up_details(self, force: bool = False) -> bool:
        """Look up the website and the one-year growth of every security that needs them.

        A website is for stocks, ETFs and funds (shown as the company icon), growth for every kind.
        The figures are already saved, so a vendor that stops answering only ends this step; the
        securities left are tried at the next refresh. A few failures in a row are skipped.
        """
        website, history = self._website, self._history
        if website is None and history is None:
            return True
        now = self._clock()
        website_before = now + 1 if force else now - PROFILE_FRESH_DAYS * _DAY
        growth_before = now + 1 if force else now - CAGR_FRESH_DAYS * _DAY
        due = outside_in(self._store.lookups_due(website_before, growth_before))
        # The count covers every security with figures, so what an earlier run already looked up
        # counts as done and the bar does not start again from zero.
        _, ready = self._store.counts()
        with self._lock:
            self._phase = "profiles"
            self._total = max(ready, len(due))
            self._done = self._total - len(due)

        def look_up(item: Lookup) -> tuple[str, float | None, list[float]] | MarketDataError:
            try:
                site = ""
                if website is not None and item.website:
                    find_site = website
                    site = self._retrying(lambda: find_site(item.symbol), patient=True)
                rate = None
                trend: list[float] = []
                if history is not None and item.growth:
                    find_bars = history
                    bars = self._retrying(lambda: find_bars(item.symbol), patient=True)
                    rate = cagr(bars, 1)
                    trend = weekly_closes(bars)
            except MarketDataError as exc:
                return exc
            return site, rate, trend

        failures = 0
        with closing(self._fetch_each(look_up, due)) as results:
            for item, found in results:
                if self._stop.is_set():
                    return False
                if isinstance(found, MarketDataError):
                    failures += 1
                    if failures >= MAX_LOOKUP_FAILURES:
                        return True
                else:
                    failures = 0
                    self._save_lookup(item, *found)
                with self._lock:
                    self._done += 1
        return not self._stop.is_set()

    def _save_lookup(
        self, item: Lookup, website: str, rate: float | None, trend: list[float]
    ) -> None:
        if item.website and self._website is not None:
            self._store.set_website(item.symbol, website, self._clock())
        if item.growth and self._history is not None:
            self._store.set_cagr(
                item.symbol, None if rate is None else rate * 100, self._clock(), trend
            )

    def _fetch_each[T, R](
        self, work: Callable[[T], R], items: list[T]
    ) -> Iterator[tuple[T, R]]:
        """Yield each item with the result of ``work`` on it, as each one finishes.

        With ``threads`` at 0 the items are fetched one after another, in order. Otherwise that
        many run at once and the results come back in the order they finish. Only the caller
        saves anything, so the store is never written from two threads at once. Closing the
        iterator drops the items not yet started.
        """
        workers = self.threads
        if workers == 0:
            for item in items:
                yield item, work(item)
            return
        pool = ThreadPoolExecutor(max_workers=workers, thread_name_prefix="screener-fetch")
        try:
            futures = {pool.submit(work, item): item for item in items}
            for future in as_completed(futures):
                yield futures[future], future.result()
        finally:
            pool.shutdown(wait=False, cancel_futures=True)

    def _retrying[T](self, call: Callable[[], T], *, patient: bool = False) -> T:
        """Return ``call()``, waiting and trying again while the vendor limits the requests.

        The waits grow to a few minutes. Once they run out the error is raised, which stops the
        refresh (what was saved stays, so the next one carries on), unless ``patient``: then it
        keeps waiting at the longest pause until the vendor answers or the refresh is stopped.
        """
        while True:
            self._wait_out_pause()
            try:
                result = call()
            except RateLimitError:
                if self._stop.is_set() or not self._start_pause(patient):
                    raise
            else:
                with self._lock:
                    self._level = 0
                return result

    def _start_pause(self, patient: bool) -> bool:
        """Pause every request for a while, longer each time; return whether one is now on.

        Requests that hit the limit together share one pause, so the vendor gets a real rest.
        """
        with self._lock:
            now = self._clock()
            if now < self._resume_at:
                return True
            if self._level >= len(RATE_LIMIT_WAITS) and not patient:
                return False
            wait = RATE_LIMIT_WAITS[min(self._level, len(RATE_LIMIT_WAITS) - 1)]
            self._level += 1
            self._resume_at = now + wait
            return True

    def _wait_out_pause(self) -> None:
        """Hold a request back until the current pause, if there is one, is over."""
        while not self._stop.is_set():
            with self._lock:
                left = self._resume_at - self._clock()
            if left <= 0:
                return
            self._stop.wait(min(left, 1.0))

    def _load_snapshots(self, symbols: list[str]) -> list[Snapshot]:
        return self._retrying(lambda: self._snapshots(symbols))

    def _rates(self, currencies: Iterable[str]) -> dict[str, float]:
        """Return the US dollars one unit of each currency is worth, as far as the vendor knows."""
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
