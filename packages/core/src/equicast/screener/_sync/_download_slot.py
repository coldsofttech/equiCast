"""One Screener download at a time, because every user on a computer shares one IP address."""

from __future__ import annotations

from typing import TYPE_CHECKING

if TYPE_CHECKING:
    import threading


class _DownloadSlot:
    """A lock a refresh holds while it downloads; a waiting refresh gives up when told to stop."""

    def __init__(self) -> None:
        import threading

        self._lock = threading.Lock()

    def acquire(self, stop: threading.Event) -> bool:
        """Wait for the slot; return ``False`` if ``stop`` was set first."""
        from equicast.screener._sync._settings import DOWNLOAD_POLL_SECONDS

        while not self._lock.acquire(timeout=DOWNLOAD_POLL_SECONDS):
            if stop.is_set():
                return False
        return True

    def release(self) -> None:
        self._lock.release()


_DOWNLOAD_SLOT = _DownloadSlot()
