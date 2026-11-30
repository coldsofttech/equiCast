"""Holding requests back while the vendor is limiting them."""

from __future__ import annotations

from typing import TYPE_CHECKING

if TYPE_CHECKING:
    import threading
    from collections.abc import Callable


class RateLimitPause:
    """Pause every request for a while, longer each time the vendor limits them."""

    def __init__(self, stop: threading.Event, clock: Callable[[], float]) -> None:
        import threading

        self._stop = stop
        self._clock = clock
        self._lock = threading.Lock()
        self._resume_at = 0.0  # requests are held back until then, to stay under the limit
        self._level = 0  # how many pauses in a row, which sets how long the next one is

    def reset(self) -> None:
        """Forget any pause, as a new refresh starts."""
        with self._lock:
            self._resume_at = 0.0
            self._level = 0

    def resume_in(self) -> float:
        """Return the seconds left of the pause, or 0 if there is none."""
        with self._lock:
            return max(0.0, self._resume_at - self._clock())

    def retrying[T](self, call: Callable[[], T], *, patient: bool = False) -> T:
        """Return ``call()``, waiting and trying again while the vendor limits the requests.

        The waits grow to a few minutes. Once they run out the error is raised, which stops the
        refresh (what was saved stays, so the next one carries on), unless ``patient``: then it
        keeps waiting at the longest pause until the vendor answers or the refresh is stopped.
        """
        from equicast_market import RateLimitError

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
        from equicast_screener.logs import logger
        from equicast_screener.sync.settings import RATE_LIMIT_WAITS

        with self._lock:
            now = self._clock()
            if now < self._resume_at:
                return True
            if self._level >= len(RATE_LIMIT_WAITS) and not patient:
                return False
            wait = RATE_LIMIT_WAITS[min(self._level, len(RATE_LIMIT_WAITS) - 1)]
            self._level += 1
            self._resume_at = now + wait
            logger.warning("Yahoo Finance is limiting requests; pausing %ss", wait)
            return True

    def _wait_out(self) -> None:
        """Hold a request back until the current pause, if there is one, is over."""
        while not self._stop.is_set():
            with self._lock:
                left = self._resume_at - self._clock()
            if left <= 0:
                return
            self._stop.wait(min(left, 1.0))
