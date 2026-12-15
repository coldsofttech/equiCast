"""Holding requests back while the vendor is limiting them."""

from __future__ import annotations

from typing import TYPE_CHECKING, TypeVar

if TYPE_CHECKING:
    import threading
    from collections.abc import Callable

_T = TypeVar("_T")


class _RateLimitPause:
    """Pause every request for a while, longer each time the vendor limits them."""

    def __init__(self, stop: threading.Event, clock: Callable[[], float]) -> None:
        import threading

        self._stop = stop
        self._clock = clock
        self._lock = threading.Lock()
        self._resume_at = 0.0  # requests are held back until then, to stay under the limit
        self._level = 0  # how many pauses in a row, which sets how long the next one is
        self._holds = 0  # how many callers asked for a hold; requests wait while there is one

    def reset(self) -> None:
        """Forget any pause, as a new refresh starts."""
        with self._lock:
            self._resume_at = 0.0
            self._level = 0

    def hold(self) -> None:
        """Hold every request back, after the one in flight, until ``release`` is called for it."""
        with self._lock:
            self._holds += 1

    def release(self) -> None:
        """Let go of one ``hold``; requests carry on once none is left."""
        with self._lock:
            self._holds = max(0, self._holds - 1)

    def resume_in(self) -> float:
        """Return the seconds left of the pause, or 0 if there is none."""
        with self._lock:
            return max(0.0, self._resume_at - self._clock())

    def retrying(self, call: Callable[[], _T], *, patient: bool = False) -> _T:
        """Return ``call()``, waiting and trying again while the vendor limits the requests.

        The waits grow to a few minutes. Once they run out the error is raised, which stops the
        refresh (what was saved stays, so the next one carries on), unless ``patient``: then it
        keeps waiting at the longest pause until the vendor answers or the refresh is stopped.
        """
        from equicast.errors import RateLimitError

        while True:
            self._wait_out()
            try:
                result = call()
            except RateLimitError:
                if self._stop.is_set() or not self._start(patient):
                    raise
            else:
                with self._lock:
                    self._level = 0
                return result

    def _start(self, patient: bool) -> bool:
        """Pause every request for a while, longer each time; return whether one is now on.

        Requests that hit the limit together share one pause, so the vendor gets a real rest.
        """
        from equicast.screener._logs import _logger
        from equicast.screener._sync._settings import _RATE_LIMIT_WAITS

        with self._lock:
            now = self._clock()
            if now < self._resume_at:
                return True
            if self._level >= len(_RATE_LIMIT_WAITS) and not patient:
                return False
            wait = _RATE_LIMIT_WAITS[min(self._level, len(_RATE_LIMIT_WAITS) - 1)]
            self._level += 1
            self._resume_at = now + wait
            _logger.warning("Yahoo Finance is limiting requests; pausing %ss", wait)
            return True

    def _wait_out(self) -> None:
        """Hold a request back until the current pause, if there is one, is over."""
        while not self._stop.is_set():
            with self._lock:
                left = self._resume_at - self._clock()
                held = self._holds > 0
            if left <= 0 and not held:
                return
            self._stop.wait(min(left, 1.0) if left > 0 else 0.1)
