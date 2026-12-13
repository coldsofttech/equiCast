import threading

import pytest

from equicast.errors import MarketDataError, RateLimitError
from equicast.screener._sync import _settings
from equicast.screener._sync._pause import _RateLimitPause


class Clock:
    def __init__(self) -> None:
        self.now = 1000.0

    def __call__(self) -> float:
        return self.now


class SteppingStop(threading.Event):
    """An event whose waiting moves the clock on instead of really waiting."""

    def __init__(self, clock: Clock) -> None:
        super().__init__()
        self._clock = clock

    def wait(self, timeout: float | None = None) -> bool:
        self._clock.now += timeout or 0.0
        return self.is_set()


@pytest.fixture
def clock() -> Clock:
    return Clock()


@pytest.fixture
def stop(clock: Clock) -> SteppingStop:
    return SteppingStop(clock)


@pytest.fixture
def pause(stop: SteppingStop, clock: Clock, monkeypatch: pytest.MonkeyPatch) -> _RateLimitPause:
    monkeypatch.setattr(_settings, "_RATE_LIMIT_WAITS", (5, 10))
    return _RateLimitPause(stop, clock)


class Flaky:
    """A call that is limited a number of times and then answers."""

    def __init__(self, failures: int) -> None:
        self.failures = failures
        self.calls = 0

    def __call__(self) -> str:
        self.calls += 1
        if self.calls <= self.failures:
            raise RateLimitError("slow down")
        return "ok"


def test_an_answer_is_returned_without_waiting(pause: _RateLimitPause, clock: Clock) -> None:
    assert pause.retrying(Flaky(0)) == "ok"
    assert clock.now == 1000.0


def test_a_limited_call_is_tried_again_after_the_pause(
    pause: _RateLimitPause, clock: Clock
) -> None:
    call = Flaky(1)

    assert pause.retrying(call) == "ok"
    assert call.calls == 2
    assert clock.now >= 1005.0


def test_the_pauses_grow_with_each_limit_in_a_row(pause: _RateLimitPause, clock: Clock) -> None:
    call = Flaky(2)

    assert pause.retrying(call) == "ok"
    assert clock.now >= 1000.0 + 5 + 10


def test_the_error_is_raised_once_the_waits_run_out(pause: _RateLimitPause) -> None:
    call = Flaky(99)

    with pytest.raises(RateLimitError):
        pause.retrying(call)
    assert call.calls == 3  # the first try and one after each of the two waits


def test_a_patient_call_keeps_waiting_at_the_longest_pause(
    pause: _RateLimitPause, clock: Clock
) -> None:
    call = Flaky(5)

    assert pause.retrying(call, patient=True) == "ok"
    assert call.calls == 6
    assert clock.now >= 1000.0 + 5 + 10 * 4


def test_a_stopped_refresh_does_not_wait_or_retry(
    pause: _RateLimitPause, stop: SteppingStop
) -> None:
    stop.set()
    call = Flaky(99)

    with pytest.raises(RateLimitError):
        pause.retrying(call, patient=True)
    assert call.calls == 1


def test_other_errors_pass_through(pause: _RateLimitPause) -> None:
    def call() -> str:
        raise MarketDataError("offline")

    with pytest.raises(MarketDataError):
        pause.retrying(call)


def test_an_answer_ends_the_run_of_limits(pause: _RateLimitPause) -> None:
    pause.retrying(Flaky(2))

    assert pause._level == 0
    assert pause.retrying(Flaky(1)) == "ok"  # starts again from the shortest wait


def test_resume_in_counts_down_the_pause(pause: _RateLimitPause, clock: Clock) -> None:
    assert pause.resume_in() == 0.0

    pause._start(patient=False)
    assert pause.resume_in() == 5.0

    clock.now += 2
    assert pause.resume_in() == 3.0

    clock.now += 10
    assert pause.resume_in() == 0.0


def test_requests_limited_together_share_one_pause(pause: _RateLimitPause) -> None:
    pause._start(patient=False)
    pause._start(patient=False)

    assert pause._level == 1
    assert pause.resume_in() == 5.0


def test_reset_forgets_the_pause(pause: _RateLimitPause) -> None:
    pause._start(patient=False)

    pause.reset()

    assert pause.resume_in() == 0.0
    assert pause._level == 0
