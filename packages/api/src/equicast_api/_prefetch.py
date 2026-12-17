"""Downloads price history in the background, so what needs it finds it already kept.

A portfolio's charts and risk rating need one history per holding, and each takes a moment, so
asking when a page needs them makes the page wait. The account screens queue their holdings here
as soon as they are shown, and by the time a chart asks, most are kept.
"""

from __future__ import annotations

import logging
import time
from functools import cache
from typing import TYPE_CHECKING, Annotated

from fastapi import Depends

from equicast_api._live_watch import _key

if TYPE_CHECKING:
    import queue
    import threading
    from collections.abc import Callable, Iterable

logger = logging.getLogger(__name__)


#: How many symbols may wait for a worker, and how many finished ones are remembered before the
#: ones past the recheck time are forgotten.
_MAX_QUEUED = 10_000
_MAX_REMEMBERED = 5_000


class HistoryPrefetch:
    """A few worker threads that fetch the symbols asked for, once each."""

    def __init__(self, workers: int, recheck_seconds: float) -> None:
        import queue
        import threading

        self._workers = max(1, workers)
        self._recheck = recheck_seconds
        self._queue: queue.Queue[tuple[str, str, Callable[[str], object]] | None] = queue.Queue(
            _MAX_QUEUED
        )
        self._lock = threading.Lock()
        self._queued: set[tuple[str, str]] = set()
        self._done: dict[tuple[str, str], float] = {}
        self._threads: list[threading.Thread] = []

    def request(self, scope: str, symbols: Iterable[str], fetch: Callable[[str], object]) -> int:
        """Queue each symbol that is not already queued or fetched lately; return how many.

        ``scope`` keeps one user's symbols apart from another's. ``fetch`` is called with a
        symbol, on a worker thread, and its result and any error are dropped: the point is that
        what it fetches is kept for the next request.
        """
        import queue

        now = time.monotonic()
        added = 0
        with self._lock:
            for symbol in dict.fromkeys(symbols):
                key = _key(scope, symbol)
                finished = self._done.get(key)
                if key in self._queued or (finished is not None and now - finished < self._recheck):
                    continue
                try:
                    self._queue.put_nowait((scope, symbol, fetch))
                except queue.Full:
                    break
                self._queued.add(key)
                added += 1
            if added:
                self._start()
        return added

    def stop(self, wait: float = 1.0) -> None:
        """Tell the workers to stop once the symbol they are on is done, and wait for them."""
        import queue

        with self._lock:
            threads, self._threads = self._threads, []
            for _ in threads:
                try:
                    self._queue.put_nowait(None)
                except queue.Full:
                    break
        for thread in threads:
            thread.join(wait)

    def join(self) -> None:
        """Wait until everything queued has been fetched."""
        self._queue.join()

    def _forget_old(self) -> None:
        """Forget the symbols fetched so long ago that they would be fetched again anyway."""
        now = time.monotonic()
        for key in [k for k, at in self._done.items() if now - at >= self._recheck]:
            del self._done[key]

    def _start(self) -> None:
        import threading

        self._threads = [t for t in self._threads if t.is_alive()]
        while len(self._threads) < self._workers:
            thread = threading.Thread(target=self._run, name="history-prefetch", daemon=True)
            self._threads.append(thread)
            thread.start()

    def _run(self) -> None:
        while True:
            item = self._queue.get()
            if item is None:
                self._queue.task_done()
                return
            scope, symbol, fetch = item
            key = _key(scope, symbol)
            try:
                fetch(symbol)
            except Exception:
                logger.debug("history prefetch failed for %s", symbol, exc_info=True)
            finally:
                with self._lock:
                    self._queued.discard(key)
                    self._done[key] = time.monotonic()
                    if len(self._done) > _MAX_REMEMBERED:
                        self._forget_old()
                self._queue.task_done()


@cache
def get_history_prefetch() -> HistoryPrefetch:
    """Return the background history downloader, created once per process."""
    from equicast_api._config import PREFETCH_RECHECK_SECONDS, PREFETCH_WORKERS

    return HistoryPrefetch(PREFETCH_WORKERS, PREFETCH_RECHECK_SECONDS)


Prefetch = Annotated[HistoryPrefetch, Depends(get_history_prefetch)]
