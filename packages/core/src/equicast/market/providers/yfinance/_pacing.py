"""Paces Yahoo Finance requests: a few at once, spaced apart, retried and backed off."""

from __future__ import annotations

from functools import cache
from typing import TYPE_CHECKING, Any

if TYPE_CHECKING:
    from collections.abc import Callable

    from equicast.market.providers.yfinance._limiter import _Limiter


_last_call: float | None = None
_last_history_call: float | None = None


@cache
def _limiter() -> _Limiter:
    """Return the limiter shared by every Yahoo request in the process."""
    from equicast.market._settings import (
        _FOREGROUND_SLOTS,
        _MAX_CONCURRENT,
        _RAMP_UP_AFTER,
        _RATE_LIMIT_PAUSE_SECONDS,
    )
    from equicast.market.providers.yfinance._limiter import _Limiter

    return _Limiter(_MAX_CONCURRENT, _FOREGROUND_SLOTS, _RATE_LIMIT_PAUSE_SECONDS, _RAMP_UP_AFTER)


@cache
def _history_limiter() -> _Limiter:
    """Return the limiter for history requests, which run apart from the others.

    They are light chart requests and a portfolio needs one per holding, so they get their own
    permits and spacing, and never hold up a search or a price.
    """
    from equicast.market._settings import (
        _HISTORY_MAX_CONCURRENT,
        _RAMP_UP_AFTER,
        _RATE_LIMIT_PAUSE_SECONDS,
    )
    from equicast.market.providers.yfinance._limiter import _Limiter

    return _Limiter(_HISTORY_MAX_CONCURRENT, 0, _RATE_LIMIT_PAUSE_SECONDS, _RAMP_UP_AFTER)


@cache
def _spacing_lock() -> Any:
    """Return the lock that hands out request start times."""
    import threading

    return threading.Lock()


def _start_time(last: float | None, interval: float) -> tuple[float, float]:
    """Return now and the time the next request may start, ``interval`` after the last."""
    import time

    now = time.monotonic()
    return now, now if last is None else max(now, last + interval)


def _wait_for_slot() -> None:
    """Sleep so that Yahoo requests start at least ``_MIN_INTERVAL_SECONDS`` apart.

    Each caller is given the next free start time, so concurrent callers queue up one interval
    apart instead of all waiting for the same moment.
    """
    import time

    from equicast.market._settings import _MIN_INTERVAL_SECONDS

    global _last_call
    with _spacing_lock():
        now, start = _start_time(_last_call, _MIN_INTERVAL_SECONDS)
        _last_call = start
    if start > now:
        time.sleep(start - now)


def _wait_for_history_slot() -> None:
    """Like :func:`_wait_for_slot`, for history requests, which are spaced on their own."""
    import time

    from equicast.market._settings import _HISTORY_MIN_INTERVAL_SECONDS

    global _last_history_call
    with _spacing_lock():
        now, start = _start_time(_last_history_call, _HISTORY_MIN_INTERVAL_SECONDS)
        _last_history_call = start
    if start > now:
        time.sleep(start - now)


def _is_rate_limit(exc: Exception) -> bool:
    """Return whether Yahoo refused the request for being one of too many."""
    from equicast.errors import RateLimitError

    text = str(exc)
    return isinstance(exc, RateLimitError) or "429" in text or "Too Many Requests" in text


def _paced(
    *, background: bool, history: bool = False
) -> Callable[[Callable[..., Any]], Callable[..., Any]]:
    """Make a provider method wait for a permit and a start time, and retry it on failure.

    Background work (prices) may not use the slot kept free for searches and for adding a holding.
    ``history`` requests are paced on their own, faster than the rest. A failed request is
    retried with exponential backoff and jitter, and the backoff sleep happens with no permit
    held, so one failing request never stalls the others.
    """

    def decorate[T](method: Callable[..., T]) -> Callable[..., T]:
        from functools import wraps

        @wraps(method)
        def wrapper(*args: Any, **kwargs: Any) -> T:
            import random
            import time

            from equicast.errors import MarketDataError
            from equicast.market._logs import _logger
            from equicast.market._settings import (
                _BASE_DELAY_SECONDS,
                _MAX_DELAY_SECONDS,
                _MAX_RETRIES,
            )
            from equicast.market.providers.yfinance._failures import (
                _recent_failure,
                _remember_failure,
            )

            target = next((a for a in args[1:] if isinstance(a, str)), "-")
            if (recent := _recent_failure(method.__name__, target)) is not None:
                raise recent
            limiter = _history_limiter() if history else _limiter()
            wait = _wait_for_history_slot if history else _wait_for_slot
            for attempt in range(_MAX_RETRIES + 1):
                limiter.acquire(background=background)
                failure: MarketDataError | None = None
                started = time.monotonic()
                try:
                    wait()
                    result = method(*args, **kwargs)
                except MarketDataError as exc:
                    failure = exc
                    if _is_rate_limit(exc):
                        limiter.back_off()
                else:
                    return result
                finally:
                    limiter.release(succeeded=failure is None)
                    _logger.debug(
                        "yahoo %s %s: %.0f ms, %s",
                        method.__name__,
                        target,
                        (time.monotonic() - started) * 1000,
                        "ok" if failure is None else "failed",
                    )
                if attempt == _MAX_RETRIES:
                    _logger.warning("%s failed for %s, retries exhausted", method.__name__, target)
                    if not _is_rate_limit(failure):
                        _remember_failure(method.__name__, target, failure)
                    raise failure
                _logger.warning(
                    "%s failed for %s (try %d of %d): %s",
                    method.__name__,
                    target,
                    attempt + 1,
                    _MAX_RETRIES + 1,
                    failure,
                )
                delay = min(_MAX_DELAY_SECONDS, _BASE_DELAY_SECONDS * 2**attempt)
                time.sleep(delay * random.uniform(0.5, 1.0))  # noqa: S311
            raise AssertionError("unreachable")  # pragma: no cover

        return wrapper

    return decorate


_one_at_a_time = _paced(background=False)
"""Wrap a method for a request someone is waiting on, such as a search."""

_in_background = _paced(background=True)
"""Wrap a method for background work, such as prices, that must leave a slot free."""

_for_history = _paced(background=True, history=True)
"""Wrap a history or intraday method, which is paced on its own."""
