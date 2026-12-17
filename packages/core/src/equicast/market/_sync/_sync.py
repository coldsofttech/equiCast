"""The background job that keeps the shared market database up to date."""

from __future__ import annotations

import threading
from typing import TYPE_CHECKING

from equicast.market._sync._steps import _Steps
from equicast.market._sync._threads import _Threads, _max_threads

if TYPE_CHECKING:
    from collections.abc import Callable

    from equicast.market._models import Quote
    from equicast.market._provider import MarketDataProvider
    from equicast.market.providers import Provider
    from equicast.market._store import _MarketStore
    from equicast.market._sync._status import MarketSyncStatus


class MarketSync(_Threads, _Steps):
    """Fetches prices, history and instrument data for every symbol in scope into the database.

    Only one run is active at a time. It saves after each step, so a stopped run carries on at
    the next start, and a symbol that keeps failing is skipped and retried later.

    Args:
        store: The market database's store.
        provider: The vendor to fetch from.
        symbols: Returns every symbol in scope, such as all users' holdings and watchlists.
        bases: Returns each user's base currency, which decides the FX pairs to fetch.
    """

    def __init__(
        self,
        store: _MarketStore,
        provider: MarketDataProvider,
        symbols: Callable[[], list[str]],
        bases: Callable[[], set[str]] = set,
        initial_minutes: Callable[[], int | None] = lambda: None,
    ) -> None:
        self._store, self._provider, self._symbols, self._bases = store, provider, symbols, bases
        self._initial_minutes = initial_minutes
        self._lock = threading.Lock()
        self._stop = threading.Event()
        self._thread: threading.Thread | None = None
        self._ticker: threading.Thread | None = None
        self._halt = threading.Event()
        self._queue: list[str] = []
        self._state, self._error = "idle", None
        self._init_steps()

    @classmethod
    def open(
        cls,
        provider: Provider,
        symbols: Callable[[], list[str]],
        bases: Callable[[], set[str]] = set,
        initial_minutes: Callable[[], int | None] = lambda: None,
    ) -> MarketSync:
        """Open the shared market database (made on first use) and return a sync over it.

        Raises:
            ImportError: If the vendor's extra is not installed.
        """
        from equicast.market.providers import Provider

        if provider is not Provider.YAHOO_FINANCE:
            raise ValueError(f"unsupported provider: {provider}")
        from equicast.market.providers.yfinance import _YahooProvider

        from equicast.market._db import _MarketDatabase
        from equicast.market._db._paths import _market_db_path
        from equicast.market._store import _MarketStore

        return cls(_MarketStore(_MarketDatabase(_market_db_path())), _YahooProvider(), symbols, bases, initial_minutes
        )

    def status(self) -> MarketSyncStatus:
        """Return the sync's state and progress."""
        from equicast.market._sync._status import MarketSyncStatus

        pending = len(self._pending(self._scope())) if self._state != "running" else 0
        return MarketSyncStatus(
            self._state, self._done, self._total, pending,
            self._store._meta("last_completed"), self._error, self._limited, self.threads,
            _max_threads(), self.refresh_minutes,
        )

    def quotes(self, symbols: list[str]) -> dict[str, tuple[Quote, str]]:
        """Return the stored latest price of each symbol that has one, with when it was reported.

        The result is keyed by the symbol in upper case. The caller never waits on the vendor: a
        symbol with no stored price is put first in the sync's line, which fetches and stores it in
        the background, so a later call finds it.
        """
        from equicast.market._models import Quote

        wanted = list(dict.fromkeys(s.upper() for s in symbols))
        stored = self._store._prices(wanted)
        if missing := [s for s in wanted if s not in stored]:
            self.request(missing)
        return {
            s: (Quote(p.price, p.previous_close, p.currency), p.as_of) for s, p in stored.items()
        }

    def request(self, symbols: list[str]) -> None:
        """Put symbols first in line (a holding was added) and start a run if none is active."""
        with self._lock:
            self._queue.extend(s.upper() for s in symbols if s.upper() not in self._queue)
        self.start()

    def start(self, force: bool = False) -> bool:
        """Start a run in the background; return ``False`` if one is already active.

        With ``force`` an active run is stopped and a new one started in its place, which picks
        up the current settings.
        """
        with self._lock:
            if self._state == "running":
                if force:
                    self._restart()
                return force
            self._state, self._error, self._done, self._total = "running", None, 0, 0
            self._stop.clear()
            self._thread = threading.Thread(target=self._run, name="market-sync", daemon=True)
            self._thread.start()
        return True

    def _restart(self) -> None:
        """Stop the active run and start a fresh one once it has ended."""
        old = self._thread
        self._stop.set()

        def again() -> None:
            if old is not None:
                old.join()
            self.start()

        threading.Thread(target=again, name="market-sync-restart", daemon=True).start()

    def start_if_due(self) -> bool:
        """Start a run if anything is due; return whether one was started."""
        return bool(self._pending(self._scope())) and self.start()

    def begin(self) -> None:
        """Check for due work now and then every minute, until :meth:`stop`."""
        from equicast.market._sync._settings import _settings

        if self._ticker is not None and self._ticker.is_alive():
            return
        tick = _settings()["tick_seconds"]
        self._halt.clear()

        def loop() -> None:
            while not self._halt.is_set():
                self.start_if_due()
                self._halt.wait(tick)

        self._ticker = threading.Thread(target=loop, name="market-sync-tick", daemon=True)
        self._ticker.start()

    def stop(self, wait: float | None = None) -> None:
        """Stop the run and the schedule; the run ends after the fetches already in flight."""
        self._halt.set()
        self._stop.set()
        thread = self._thread
        if wait is not None and thread is not None and thread.is_alive():
            thread.join(wait)

    def checkpoint(self) -> None:
        """Move the database's write-ahead log into the file."""
        self._store._database.checkpoint()

    def _scope(self) -> list[str]:
        """Return the symbols in scope, requested ones first."""
        with self._lock:
            first = list(self._queue)
        everything = list(dict.fromkeys(s.upper() for s in self._symbols() if s))
        return [*(s for s in first if s in everything), *(s for s in everything if s not in first)]

    def _run(self) -> None:
        from equicast.market._logs import _logger

        try:
            symbols = self._scope()
            self._total = len(self._pending(symbols))
            self._price_step([s for s, d in self._pending(symbols) if d == "price"])
            fx = self._fx_pairs(symbols)
            if fx:
                self._total += len(fx)
                self._price_step([s for s, d in self._pending(fx) if d == "price"])
            with self._lock:
                requested = set(self._queue)
            # Symbols just added or imported go through every dataset first, then the rest.
            first = [s for s in symbols if s in requested]
            for group in (first, [s for s in symbols if s not in requested]):
                if group:
                    self._datasets_step(group)
            if not self._stop.is_set():
                from equicast.market._store._state import _now

                self._store._set_meta("last_completed", _now())
            with self._lock:
                self._queue.clear()
            self._state = "idle"
        except Exception as exc:  # noqa: BLE001
            _logger.exception("market sync failed")
            self._state, self._error = "failed", str(exc)
        finally:
            self.checkpoint()
