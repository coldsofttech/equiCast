"""Keeps the latest price of the instruments people are viewing fresh in a background thread.

Requests only read what the thread last stored, so they never wait on the market data vendor.
"""

from __future__ import annotations

import logging
import threading
import time
from dataclasses import dataclass
from datetime import UTC, datetime
from typing import TYPE_CHECKING

if TYPE_CHECKING:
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


class LiveQuotes:
    """Refresh watched symbols every few minutes; forget those nobody has asked about lately."""

    def __init__(self, fetch: Callable[[str, str], Quote | None]) -> None:
        self._fetch = fetch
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

    def forget(self, prefix: str) -> None:
        """Stop watching every symbol whose provider key starts with ``prefix``."""
        with self._lock:
            for key in [k for k in self._watches if k[0].startswith(prefix)]:
                del self._watches[key]

    def stop(self) -> None:
        """Stop the background thread."""
        self._stop.set()

    def _start(self) -> None:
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
            for key in due:
                try:
                    quote = self._fetch(*key)
                except Exception:
                    logger.warning("live quote refresh failed", exc_info=True)
                    quote = None
                with self._lock:
                    watch = self._watches.get(key)
                    if watch is None:
                        continue
                    if quote is not None:
                        watch.quote, watch.updated = quote, datetime.now(UTC)
                    watch.due = time.monotonic() + watch.interval
