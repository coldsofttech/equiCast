"""A lock shared by every thread and process that writes one settings file."""

from __future__ import annotations

import sys
from contextlib import contextmanager
from typing import TYPE_CHECKING

from equicast_addon_api._errors import AddonError

if TYPE_CHECKING:
    from collections.abc import Iterator
    from pathlib import Path

_TIMEOUT_SECONDS = 10.0
_DELAY_SECONDS = 0.02


@contextmanager
def _locked(path: Path) -> Iterator[None]:
    """Hold the lock file next to ``path``, creating the folder when it is missing."""
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.with_name(f"{path.name}.lock").open("a+b") as handle:
        _acquire(handle.fileno(), path)
        try:
            yield
        finally:
            _release(handle.fileno())


def _acquire(descriptor: int, path: Path) -> None:
    import time

    deadline = time.monotonic() + _TIMEOUT_SECONDS
    while not _try_lock(descriptor):
        if time.monotonic() > deadline:
            raise AddonError(
                f"The settings file {path} is locked.",
                "Close other copies of equiCast and try again.",
            )
        time.sleep(_DELAY_SECONDS)


def _try_lock(descriptor: int) -> bool:
    try:
        if sys.platform == "win32":
            import msvcrt
            import os

            os.lseek(descriptor, 0, os.SEEK_SET)
            msvcrt.locking(descriptor, msvcrt.LK_NBLCK, 1)
        else:
            import fcntl

            fcntl.flock(descriptor, fcntl.LOCK_EX | fcntl.LOCK_NB)
    except OSError:
        return False
    return True


def _release(descriptor: int) -> None:
    if sys.platform == "win32":
        import msvcrt
        import os

        os.lseek(descriptor, 0, os.SEEK_SET)
        msvcrt.locking(descriptor, msvcrt.LK_UNLCK, 1)
    else:
        import fcntl

        fcntl.flock(descriptor, fcntl.LOCK_UN)
