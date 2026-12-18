"""Remembers Yahoo requests that failed for good, so a delisted symbol is not asked about again."""

from __future__ import annotations

import threading
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from equicast.errors import MarketDataError

_lock = threading.Lock()
_failed: dict[tuple[str, str], tuple[float, MarketDataError]] = {}


def _recent_failure(method: str, target: str) -> MarketDataError | None:
    """Return the failure that ended ``method`` for ``target`` lately, or ``None`` to try again."""
    import time

    from equicast.market._settings import _FAILURE_MEMORY_SECONDS

    with _lock:
        found = _failed.get((method, target))
        if found is None:
            return None
        failed_at, failure = found
        if time.monotonic() - failed_at < _FAILURE_MEMORY_SECONDS:
            return failure
        del _failed[(method, target)]
        return None


def _remember_failure(method: str, target: str, failure: MarketDataError) -> None:
    """Remember that ``method`` failed for ``target`` after every retry."""
    import time

    with _lock:
        _failed[(method, target)] = (time.monotonic(), failure)


def _forget_failures() -> None:
    """Forget every remembered failure."""
    with _lock:
        _failed.clear()
