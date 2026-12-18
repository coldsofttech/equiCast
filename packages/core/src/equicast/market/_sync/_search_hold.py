"""Keeps the background sync out of the way of a search someone is waiting on."""

from __future__ import annotations

import threading
from typing import TYPE_CHECKING


class _SearchHold:
    """Lets a search take the vendor ahead of the sync.

    With several threads the sync leaves one free for the search. With one thread, or none, it
    waits before its next fetch until the search is over.
    """

    _stop: threading.Event
    _search_until: float = 0.0

    if TYPE_CHECKING:

        @property
        def threads(self) -> int:
            """How many fetches run at once."""
            ...

    def hold_for_search(self) -> None:
        """Tell the sync a search is open; it makes way for a few seconds per call."""
        import time

        from equicast.market._sync._settings import _settings

        self._search_until = time.monotonic() + _settings()["search_hold_seconds"]

    def _searching(self) -> bool:
        import time

        return time.monotonic() < self._search_until

    def _wait_for_search(self) -> None:
        """Wait while a search is open and the sync has no thread to spare."""
        while self.threads <= 1 and self._searching() and not self._stop.is_set():
            self._stop.wait(0.25)

    def _workers(self, stage: tuple[str, ...]) -> int:
        """Return how many fetches of a stage run at once: the threads, up to the stage's cap.

        While a search is open one thread is left free for it.
        """
        from equicast.market._sync._settings import _settings

        if self.threads == 0:
            return 0
        caps = _settings()["worker_cap"]
        count = int(min([self.threads, *(caps[d] for d in stage if d in caps)]))
        return max(1, count - 1) if self.threads > 1 and self._searching() else count
