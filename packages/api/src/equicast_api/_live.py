"""Keeps the latest price of the instruments people are viewing fresh in a background thread.

Requests only read what the thread last stored, so they never wait on the market data vendor.
"""

from __future__ import annotations

import logging
import time
from dataclasses import dataclass
from datetime import UTC, datetime
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    import threading
    from collections.abc import Callable

    from equicast.market import Quote

logger = logging.getLogger(__name__)


@dataclass
class _Watch:
    interval: float
    last_seen: float
    due: float
    quote: Quote | None = None
    updated: datetime | None = None
    #: How many times in a row the market could not price it, and when to ask again.
    misses: int = 0
    retry_at: float = 0.0


def _delay(misses: int) -> float:
    """Return how long to leave a symbol alone after this many misses in a row."""
    from equicast_api._config import MISS_BASE_SECONDS, MISS_MAX_SECONDS

    return min(MISS_BASE_SECONDS * 2 ** (misses - 1), MISS_MAX_SECONDS)


class LiveQuotes:
    """Refresh watched symbols every few minutes; forget those nobody has asked about lately."""

    def __init__(
        self,
        fetch: Callable[[str, str], Quote | None],
        fetch_many: Callable[[str, list[str]], dict[str, Quote]] | None = None,
    ) -> None:
        """Refresh with ``fetch`` for one symbol, or ``fetch_many`` for a provider's due symbols.

        ``fetch_many`` answers with a quote for each symbol it could price, keyed in lower case.
        """
        import threading

        self._fetch = fetch
        self._fetch_many = fetch_many
        self._watches: dict[tuple[str, str], _Watch] = {}
        self._lock = threading.Lock()
        self._stop = threading.Event()
        self._thread: threading.Thread | None = None

    def watch(
        self, provider: str, symbol: str, minutes: int
    ) -> tuple[Quote | None, datetime | None]:
        """Start (or keep) watching a symbol and return its latest stored quote, if any."""
        key = (provider, symbol.strip().casefold())
        now = time.monotonic()
        with self._lock:
            watch = self._watches.get(key)
            if watch is None:
                watch = self._watches[key] = _Watch(minutes * 60.0, now, now)
            watch.interval = minutes * 60.0
            watch.last_seen = now
            self._start()
            return watch.quote, watch.updated

    def store(self, provider: str, symbol: str, quote: Quote) -> None:
        """Keep a quote fetched elsewhere, so the symbol is not fetched again until it is due."""
        with self._lock:
            watch = self._watches.get((provider, symbol.strip().casefold()))
            if watch is not None:
                watch.quote, watch.updated = quote, datetime.now(UTC)
                watch.misses = 0
                watch.due = time.monotonic() + watch.interval

    def cooling(self, provider: str, symbol: str) -> bool:
        """Return whether the market failed to price the symbol lately, so it is left alone."""
        with self._lock:
            watch = self._watches.get((provider, symbol.strip().casefold()))
            return (
                watch is not None
                and watch.quote is None
                and watch.misses > 0
                and time.monotonic() < watch.retry_at
            )

    def miss(self, provider: str, symbol: str) -> None:
        """Note that the market could not price the symbol, and wait longer before the next try."""
        with self._lock:
            watch = self._watches.get((provider, symbol.strip().casefold()))
            if watch is not None and watch.quote is None:
                self._miss(watch)

    @staticmethod
    def _miss(watch: _Watch) -> None:
        watch.misses += 1
        watch.retry_at = time.monotonic() + _delay(watch.misses)
        watch.due = watch.retry_at

    def forget(self, prefix: str) -> None:
        """Stop watching every symbol whose provider key starts with ``prefix``."""
        with self._lock:
            for key in [k for k in self._watches if k[0].startswith(prefix)]:
                del self._watches[key]

    def stop(self) -> None:
        """Stop the background thread."""
        self._stop.set()

    def _start(self) -> None:
        import threading

        if self._thread is None or not self._thread.is_alive():
            self._stop.clear()
            self._thread = threading.Thread(target=self._run, name="live-quotes", daemon=True)
            self._thread.start()

    def _run(self) -> None:
        from equicast_api._config import IDLE_SECONDS, TICK_SECONDS

        while not self._stop.wait(TICK_SECONDS):
            now = time.monotonic()
            with self._lock:
                for key in [
                    k for k, w in self._watches.items() if now - w.last_seen > IDLE_SECONDS
                ]:
                    del self._watches[key]
                due = [key for key, watch in self._watches.items() if watch.due <= now]
            for key, quote in self._refresh(due):
                with self._lock:
                    watch = self._watches.get(key)
                    if watch is None:
                        continue
                    if quote is not None:
                        watch.quote, watch.updated = quote, datetime.now(UTC)
                        watch.misses = 0
                    elif watch.quote is None:
                        self._miss(watch)
                        continue
                    watch.due = time.monotonic() + watch.interval

    def _refresh(self, due: list[tuple[str, str]]) -> list[tuple[tuple[str, str], Quote | None]]:
        """Fetch the due symbols, together per provider when that is possible."""
        results: list[tuple[tuple[str, str], Quote | None]] = []
        if self._fetch_many is not None and len(due) > 1:
            by_provider: dict[str, list[str]] = {}
            for provider, symbol in due:
                by_provider.setdefault(provider, []).append(symbol)
            for provider, symbols in by_provider.items():
                try:
                    found = self._fetch_many(provider, symbols)
                except Exception:
                    logger.warning("live quote refresh failed", exc_info=True)
                    found = {}
                results.extend(((provider, s), found.get(s)) for s in symbols)
            return results
        for key in due:
            try:
                results.append((key, self._fetch(*key)))
            except Exception:
                logger.warning("live quote refresh failed", exc_info=True)
                results.append((key, None))
        return results
