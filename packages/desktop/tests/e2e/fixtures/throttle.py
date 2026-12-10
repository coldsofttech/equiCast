"""Spacing out live calls across every ``-n`` worker, through a lock file they all share."""

from __future__ import annotations

import contextlib
import os
import tempfile
import time
from pathlib import Path
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from collections.abc import Iterator

__all__ = ["wait_for_turn"]

_LOCK = Path(tempfile.gettempdir()) / "equicast-e2e-live.lock"
_STAMP = _LOCK.with_suffix(".stamp")
# A lock this old was left behind by a worker that was killed.
_STALE = 60.0


@contextlib.contextmanager
def _locked() -> Iterator[None]:
    while True:
        try:
            os.close(os.open(_LOCK, os.O_CREAT | os.O_EXCL))
            break
        except FileExistsError, PermissionError:
            # Windows refuses, rather than reports, a file that is still being deleted.
            with contextlib.suppress(OSError):
                if time.time() - _LOCK.stat().st_mtime > _STALE:
                    _LOCK.unlink()
            time.sleep(0.1)
    try:
        yield
    finally:
        _LOCK.unlink(missing_ok=True)


def wait_for_turn(gap: float) -> None:
    """Wait until ``gap`` seconds have passed since any worker's last live call, then take it."""
    with _locked():
        try:
            last = float(_STAMP.read_text(encoding="ascii"))
        except OSError, ValueError:
            last = 0.0
        # Never longer than the gap, even if the clock has moved since the stamp was written.
        time.sleep(min(gap, max(0.0, last + gap - time.time())))
        _STAMP.write_text(str(time.time()), encoding="ascii")
