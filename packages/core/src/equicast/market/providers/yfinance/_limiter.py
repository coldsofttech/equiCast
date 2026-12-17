"""How many Yahoo requests may run at once, and how that backs off when Yahoo pushes back."""

from __future__ import annotations

import time


class _Limiter:
    """Permits for requests in flight, with a slot kept free of background work.

    A rate-limit answer halves the permits (at least 1) and pauses new requests for a while. A run
    of successes then gives them back one at a time, up to the configured maximum.
    """

    def __init__(
        self, maximum: int, reserved: int, pause_seconds: float, ramp_up_after: int
    ) -> None:
        import threading

        self._maximum = max(1, maximum)
        self._limit = self._maximum
        self._reserved = max(0, reserved)
        self._pause_seconds = pause_seconds
        self._ramp_up_after = max(1, ramp_up_after)
        self._in_flight = 0
        self._successes = 0
        self._paused_until = 0.0
        self._changed = threading.Condition()

    @property
    def limit(self) -> int:
        """Return how many requests may run at once right now."""
        return self._limit

    def _allowed(self, background: bool) -> int:
        """Return how many may be in flight for this kind of request."""
        return max(1, self._limit - self._reserved) if background else self._limit

    def acquire(self, *, background: bool = False) -> None:
        """Wait for a permit, and for any rate-limit pause to end."""
        while True:
            with self._changed:
                pause = self._paused_until - time.monotonic()
                if pause <= 0:
                    if self._in_flight < self._allowed(background):
                        self._in_flight += 1
                        return
                    self._changed.wait()
                    continue
            time.sleep(pause)

    def release(self, *, succeeded: bool) -> None:
        """Give the permit back, and give one more away after enough successes."""
        with self._changed:
            self._in_flight -= 1
            self._successes = self._successes + 1 if succeeded else 0
            if self._successes >= self._ramp_up_after and self._limit < self._maximum:
                self._limit += 1
                self._successes = 0
            self._changed.notify_all()

    def back_off(self) -> None:
        """Halve the permits (at least 1) and pause new requests, after a rate-limit answer."""
        with self._changed:
            self._limit = max(1, self._limit // 2)
            self._successes = 0
            self._paused_until = time.monotonic() + self._pause_seconds
            self._changed.notify_all()
