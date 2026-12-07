"""Keeps Yahoo Finance requests one at a time, spaced apart and retried."""

from __future__ import annotations

from functools import cache
from typing import TYPE_CHECKING, Any, TypeVar

if TYPE_CHECKING:
    from collections.abc import Callable
    from threading import Lock

_T = TypeVar("_T")

_last_call: float | None = None


@cache
def _yahoo_lock() -> Lock:
    """Return the lock that makes Yahoo requests go one by one.

    Yahoo drops connections when several requests for one page arrive at once.
    """
    import threading

    return threading.Lock()


def _wait_for_slot() -> None:
    """Sleep so that Yahoo requests start at least ``_MIN_INTERVAL_SECONDS`` apart."""
    import time

    from equicast_market.config._settings import _MIN_INTERVAL_SECONDS

    global _last_call
    if _last_call is not None:
        wait = _MIN_INTERVAL_SECONDS - (time.monotonic() - _last_call)
        if wait > 0:
            time.sleep(wait)
    _last_call = time.monotonic()


def _one_at_a_time(method: Callable[..., _T]) -> Callable[..., _T]:
    """Make a provider method wait for other Yahoo Finance requests, throttled and retried.

    Requests start at least a second apart. A failed request is retried with exponential
    backoff and jitter before the error is passed on.
    """
    from functools import wraps

    @wraps(method)
    def wrapper(*args: Any, **kwargs: Any) -> _T:
        import random
        import time

        from equicast_market import MarketDataError
        from equicast_market._logs import _logger
        from equicast_market.config._settings import (
            _BASE_DELAY_SECONDS,
            _MAX_DELAY_SECONDS,
            _MAX_RETRIES,
        )

        with _yahoo_lock():
            for attempt in range(_MAX_RETRIES + 1):
                _wait_for_slot()
                try:
                    return method(*args, **kwargs)
                except MarketDataError as exc:
                    target = next((a for a in args[1:] if isinstance(a, str)), "-")
                    if attempt == _MAX_RETRIES:
                        _logger.exception(
                            "%s failed for %s, retries exhausted", method.__name__, target
                        )
                        raise
                    _logger.warning(
                        "%s failed for %s (try %d of %d): %s",
                        method.__name__,
                        target,
                        attempt + 1,
                        _MAX_RETRIES + 1,
                        exc,
                    )
                    delay = min(_MAX_DELAY_SECONDS, _BASE_DELAY_SECONDS * 2**attempt)
                    time.sleep(delay * random.uniform(0.5, 1.0))  # noqa: S311
        raise AssertionError("unreachable")  # pragma: no cover

    return wrapper
