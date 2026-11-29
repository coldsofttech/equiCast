"""Keeps the Screener's local data up to date: on launch when it is due, and on request."""

import threading
import time
from collections.abc import Callable, Iterable
from datetime import datetime

from equicast_market import MarketDataError, Snapshot
from equicast_market.models import CompanyProfile

from equicast_screener.config import settings
from equicast_screener.currencies import DOLLAR, major_unit, rate_symbol
from equicast_screener.errors import ScreenerError
from equicast_screener.models import Listing, SyncStatus
from equicast_screener.store import ScreenerStore

_SETTINGS = settings()
BATCH_SIZE: int = _SETTINGS["batch_size"]
ROW_FRESH_HOURS: int = _SETTINGS["row_fresh_hours"]
RETRY_UNKNOWN_DAYS: int = _SETTINGS["retry_unknown_days"]
PROFILE_LIMIT: int = _SETTINGS["profile_limit"]
DEFAULT_MODE: str = _SETTINGS["default_mode"]
MODE_DAYS = {"daily": _SETTINGS["daily_days"], "weekly": _SETTINGS["weekly_days"]}
REFRESH_MODES = (*MODE_DAYS, "manual")
MAX_MARKET_CAP_USD: float = _SETTINGS["max_market_cap_usd"]
MAX_PAGE_SIZE: int = _SETTINGS["max_page_size"]
MAX_OFFSET: int = _SETTINGS["max_offset"]

_MODE_KEY = "refresh_mode"
_COMPLETED_KEY = "last_completed"
_HOUR = 3600
_DAY = 24 * _HOUR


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
        profiles: Callable[[str], CompanyProfile | None] | None = None,
    ) -> None:
        self._store = store
        self._snapshots = snapshots
        self._profiles = profiles
        self._listings = listings
        self._clock = clock
        self._lock = threading.Lock()
        self._stop = threading.Event()
        self._state = "idle"
        self._done = 0
        self._total = 0
        self._error = ""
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
        if last is None or (self._profiles is not None and self._store.unprofiled(1)):
            return True
        now = self._clock()
        if mode == "daily":
            return datetime.fromtimestamp(last).date() < datetime.fromtimestamp(now).date()
        return bool(now - last >= MODE_DAYS[mode] * _DAY)

    def status(self) -> SyncStatus:
        """Return where the current or latest refresh stands."""
        _, ready = self._store.counts()
        with self._lock:
            return SyncStatus(
                state=self._state,
                done=self._done,
                total=self._total,
                last_completed=self.last_completed(),
                refresh_mode=self.refresh_mode,
                ready=ready,
                error=self._error,
                phase=self._phase,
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
            self._phase = "prices"
        return True

    def _run(self, force: bool) -> bool:
        self._stop.clear()
        try:
            finished = self._refresh(force)
        except MarketDataError as exc:
            self._finish("failed", str(exc))
            return False
        except Exception:
            self._finish("failed", "the data could not be refreshed")
            raise
        self._finish("idle", "")
        return finished

    def _finish(self, state: str, error: str) -> None:
        with self._lock:
            self._state = state
            self._error = error

    def _refresh(self, force: bool) -> bool:
        self._store.sync_listings(self._listings())
        now = self._clock()
        fresh_before = now + 1 if force else now - ROW_FRESH_HOURS * _HOUR
        retry_before = now + 1 if force else now - RETRY_UNKNOWN_DAYS * _DAY
        due = self._store.due(fresh_before, retry_before)
        with self._lock:
            self._total = len(due)
        rates = self._rates(self._store.currencies())
        for start in range(0, len(due), BATCH_SIZE):
            if self._stop.is_set():
                return False
            batch = due[start : start + BATCH_SIZE]
            self._store.apply(batch, self._snapshots(batch), rates, self._clock())
            with self._lock:
                self._done += len(batch)
        missing = self._store.unconverted_currencies() - rates.keys()
        if missing:
            rates.update(self._rates(missing))
        self._store.convert_missing(rates)
        self._store.mark_primary(rates)
        self._store.set_meta(_COMPLETED_KEY, str(self._clock()))
        return self._profile_stocks()

    def _profile_stocks(self) -> bool:
        """Look up the sector and industry of stocks that have none, a few at a time.

        The figures are already saved, so a vendor that cannot be reached only ends this step; the
        stocks left are tried at the next refresh.
        """
        if self._profiles is None:
            return True
        symbols = self._store.unprofiled(PROFILE_LIMIT)
        with self._lock:
            self._phase = "profiles"
            self._done = 0
            self._total = len(symbols)
        for symbol in symbols:
            if self._stop.is_set():
                return False
            try:
                profile = self._profiles(symbol)
            except MarketDataError:
                return True
            sector = profile.sector if profile else ""
            industry = profile.industry if profile else ""
            self._store.set_profile(symbol, sector, industry, self._clock())
            with self._lock:
                self._done += 1
        return True

    def _rates(self, currencies: Iterable[str]) -> dict[str, float]:
        """Return the US dollars one unit of each currency is worth, as far as the vendor knows."""
        wanted = {currency for currency in currencies if currency}
        rates = {currency: 1.0 for currency in wanted if major_unit(currency) == DOLLAR}
        rates[DOLLAR] = 1.0
        symbols = sorted({rate_symbol(currency) for currency in wanted} - {rate_symbol(DOLLAR)})
        quoted: dict[str, float] = {}
        for start in range(0, len(symbols), BATCH_SIZE):
            for snapshot in self._snapshots(symbols[start : start + BATCH_SIZE]):
                if snapshot.price:
                    quoted[snapshot.symbol.upper()] = snapshot.price
        for currency in wanted:
            rate = quoted.get(rate_symbol(currency).upper())
            if rate is not None:
                rates[currency] = rate
        return rates
