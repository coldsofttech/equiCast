"""Keeps the latest price of the instruments people are viewing fresh in a background thread.

Requests only read what the thread last stored, so they never wait on the market data vendor.
"""

from __future__ import annotations

import logging
import time
from datetime import datetime
from functools import partial
from typing import TYPE_CHECKING, Any

from equicast_api._live_watch import _delay, _key, _logged, _Watch

if TYPE_CHECKING:
    import threading
    from collections.abc import Callable
    from concurrent.futures import ThreadPoolExecutor

    from equicast.market import Quote

logger = logging.getLogger(__name__)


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
        self._executor: ThreadPoolExecutor | None = None

    def watch(
        self, provider: str, symbol: str, minutes: int
    ) -> tuple[Quote | None, datetime | None]:
        """Start (or keep) watching a symbol and return its latest stored quote, if any."""
        key = _key(provider, symbol)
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
            watch = self._watches.get(_key(provider, symbol))
            if watch is not None:
                watch.keep(quote)

    def cooling(self, provider: str, symbol: str) -> bool:
        """Return whether the market failed to price the symbol lately, so it is left alone."""
        with self._lock:
            watch = self._watches.get(_key(provider, symbol))
            return (
                watch is not None
                and watch.quote is None
                and watch.misses > 0
                and time.monotonic() < watch.retry_at
            )

    def miss(self, provider: str, symbol: str) -> None:
        """Note that the market could not price the symbol, and wait longer before the next try."""
        with self._lock:
            watch = self._watches.get(_key(provider, symbol))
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
        """Stop the background thread and the workers that fetch."""
        self._stop.set()
        executor, self._executor = self._executor, None
        if executor is not None:
            executor.shutdown(wait=False, cancel_futures=True)

    def _start(self) -> None:
        import threading

        if self._thread is None or not self._thread.is_alive():
            self._stop.clear()
            self._thread = threading.Thread(target=self._run, name="live-quotes", daemon=True)
            self._thread.start()

    def _run(self) -> None:
        from equicast_api._config import TICK_SECONDS

        while not self._stop.wait(TICK_SECONDS):
            try:
                self._tick()
            except Exception:
                logger.exception("live quote refresh loop failed")

    def _tick(self) -> None:
        """Drop the symbols nobody asks about, then refresh those that are due."""
        from equicast_api._config import IDLE_SECONDS

        now = time.monotonic()
        with self._lock:
            for key in [k for k, w in self._watches.items() if now - w.last_seen > IDLE_SECONDS]:
                del self._watches[key]
            due = [key for key, watch in self._watches.items() if watch.due <= now]
        for key, quote in self._refresh(due):
            with self._lock:
                watch = self._watches.get(key)
                if watch is None:
                    continue
                if quote is not None:
                    watch.keep(quote)
                elif watch.quote is None:
                    self._miss(watch)
                else:
                    watch.due = time.monotonic() + watch.interval

    def _pool(self) -> ThreadPoolExecutor:
        from concurrent.futures import ThreadPoolExecutor

        from equicast_api._config import FETCH_WORKERS

        if self._executor is None:
            self._executor = ThreadPoolExecutor(FETCH_WORKERS, thread_name_prefix="live-fetch")
        return self._executor

    def _refresh(self, due: list[tuple[str, str]]) -> list[tuple[tuple[str, str], Quote | None]]:
        """Fetch the due symbols side by side, together per provider when that is possible.

        A fetch that takes longer than the timeout is given up on, so one hung request cannot
        hold up the other providers.
        """
        from concurrent.futures import wait

        from equicast_api._config import FETCH_TIMEOUT_SECONDS

        fetch_many = self._fetch_many
        jobs: list[tuple[list[tuple[str, str]], Callable[[], Any], Any, str]] = []
        if fetch_many is not None and len(due) > 1:
            by_provider: dict[str, list[str]] = {}
            for provider, symbol in due:
                by_provider.setdefault(provider, []).append(symbol)
            for provider, symbols in by_provider.items():
                keys = [(provider, s) for s in symbols]
                call = partial(fetch_many, provider, symbols)
                jobs.append((keys, call, {}, f"{len(symbols)} symbols ({provider})"))
        else:
            jobs = [([k], partial(self._fetch, *k), None, f"{k[1]} ({k[0]})") for k in due]
        pool = self._pool()
        futures = [pool.submit(_logged, call, default, what) for _, call, default, what in jobs]
        wait(futures, timeout=FETCH_TIMEOUT_SECONDS)
        results: list[tuple[tuple[str, str], Quote | None]] = []
        for (keys, _, default, what), future in zip(jobs, futures, strict=True):
            if future.done():
                found = future.result()
            else:
                future.cancel()
                logger.warning("live quote refresh timed out for %s", what)
                found = default
            if isinstance(found, dict):
                results.extend((key, found.get(key[1])) for key in keys)
            else:
                results.append((keys[0], found))
        return results
