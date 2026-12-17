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

if TYPE_CHECKING:
    import queue
    import threading
    from collections.abc import Callable, Iterable

logger = logging.getLogger(__name__)


class HistoryPrefetch:
    """A few worker threads that fetch the symbols asked for, once each."""

    def __init__(self, workers: int, recheck_seconds: float) -> None:
        import queue
        import threading

        self._workers = max(1, workers)
        self._recheck = recheck_seconds
        self._queue: queue.Queue[tuple[str, str, Callable[[str], object]]] = queue.Queue()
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
        now = time.monotonic()
        added = 0
        with self._lock:
            for symbol in dict.fromkeys(symbols):
                key = (scope, symbol.strip().casefold())
                finished = self._done.get(key)
                if key in self._queued or (finished is not None and now - finished < self._recheck):
                    continue
                self._queued.add(key)
                self._queue.put((scope, symbol, fetch))
                added += 1
            if added:
                self._start()
        return added

    def join(self) -> None:
        """Wait until everything queued has been fetched."""
        self._queue.join()

    def _start(self) -> None:
        import threading

        self._threads = [t for t in self._threads if t.is_alive()]
        while len(self._threads) < self._workers:
            thread = threading.Thread(target=self._run, name="history-prefetch", daemon=True)
            self._threads.append(thread)
            thread.start()

    def _run(self) -> None:
        while True:
            scope, symbol, fetch = self._queue.get()
            key = (scope, symbol.strip().casefold())
            try:
                fetch(symbol)
            except Exception:
                logger.debug("history prefetch failed for %s", symbol, exc_info=True)
            finally:
                with self._lock:
                    self._queued.discard(key)
                    self._done[key] = time.monotonic()
                self._queue.task_done()


@cache
def get_history_prefetch() -> HistoryPrefetch:
    """Return the background history downloader, created once per process."""
    from equicast_api._config import PREFETCH_RECHECK_SECONDS, PREFETCH_WORKERS

    return HistoryPrefetch(PREFETCH_WORKERS, PREFETCH_RECHECK_SECONDS)


Prefetch = Annotated[HistoryPrefetch, Depends(get_history_prefetch)]
