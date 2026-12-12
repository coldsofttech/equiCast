"""Retry file operations that Windows briefly refuses while another process has the file open."""

from __future__ import annotations

from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from collections.abc import Callable

_ATTEMPTS = 50
_DELAY_SECONDS = 0.02


def _retrying[T](operation: Callable[[], T]) -> T:
    """Run ``operation``, trying again for about a second while it raises ``PermissionError``."""
    import time

    for _ in range(_ATTEMPTS - 1):
        try:
            return operation()
        except PermissionError:
            time.sleep(_DELAY_SECONDS)
    return operation()
