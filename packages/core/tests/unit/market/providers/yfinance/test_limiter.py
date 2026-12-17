"""How many Yahoo requests run at once, the slot kept for foreground work, and the back-off."""

import threading
import time

import pytest

from equicast.errors import MarketDataError, RateLimitError
from equicast.market.providers.yfinance import _pacing as module
from equicast.market.providers.yfinance._limiter import _Limiter
from equicast.market.providers.yfinance._pacing import (
    _for_history,
    _in_background,
    _is_rate_limit,
    _wait_for_history_slot,
)

from .clock import Clock


def test_a_permit_is_given_up_to_the_limit() -> None:
    limiter = _Limiter(2, 0, 0.0, 5)
    limiter.acquire()
    limiter.acquire()
    waiting = threading.Thread(target=limiter.acquire, daemon=True)
    waiting.start()
    waiting.join(0.05)
    assert waiting.is_alive()
    limiter.release(succeeded=True)
    waiting.join(1)
    assert not waiting.is_alive()


def test_background_work_leaves_the_reserved_slot_free() -> None:
    limiter = _Limiter(2, 1, 0.0, 5)
    limiter.acquire(background=True)
    blocked = threading.Thread(target=lambda: limiter.acquire(background=True), daemon=True)
    blocked.start()
    blocked.join(0.05)
    assert blocked.is_alive()
    limiter.acquire()  # the foreground request takes the reserved slot at once


def test_background_work_always_has_one_permit() -> None:
    limiter = _Limiter(1, 1, 0.0, 5)
    limiter.acquire(background=True)
    assert limiter.limit == 1


def test_a_rate_limit_halves_the_permits_but_not_below_one() -> None:
    limiter = _Limiter(8, 0, 0.0, 5)
    for expected in (4, 2, 1, 1):
        limiter.back_off()
        assert limiter.limit == expected


def test_successes_give_the_permits_back_one_at_a_time() -> None:
    limiter = _Limiter(4, 0, 0.0, 2)
    limiter.back_off()
    assert limiter.limit == 2
    for _ in range(2):
        limiter.acquire()
        limiter.release(succeeded=True)
    assert limiter.limit == 3
    for _ in range(4):
        limiter.acquire()
        limiter.release(succeeded=True)
    assert limiter.limit == 4


def test_a_failure_restarts_the_run_of_successes() -> None:
    limiter = _Limiter(4, 0, 0.0, 2)
    limiter.back_off()
    for succeeded in (True, False, True):
        limiter.acquire()
        limiter.release(succeeded=succeeded)
    assert limiter.limit == 2


def test_new_requests_pause_after_a_rate_limit(clock: Clock) -> None:
    limiter = _Limiter(2, 0, 30.0, 5)
    limiter.back_off()
    limiter.acquire()
    assert clock.sleeps == [pytest.approx(30.0)]


@pytest.mark.parametrize(
    ("error", "expected"),
    [
        (RateLimitError("slow"), True),
        (MarketDataError("HTTP Error 429"), True),
        (MarketDataError("Too Many Requests"), True),
        (MarketDataError("could not load the price"), False),
    ],
)
def test_a_rate_limit_is_recognised(error: Exception, expected: bool) -> None:
    assert _is_rate_limit(error) is expected


class Host:
    """A class whose method runs in the background, failing as scripted."""

    def __init__(self, outcomes: list[object]) -> None:
        self.outcomes = outcomes

    @_in_background
    def fetch(self, symbol: str) -> str:
        outcome = self.outcomes.pop(0)
        if isinstance(outcome, Exception):
            raise outcome
        return symbol


def test_a_rate_limit_answer_backs_the_limiter_off(clock: Clock) -> None:
    before = module._limiter().limit
    assert Host([RateLimitError("slow"), "AAPL"]).fetch("AAPL") == "AAPL"
    assert module._limiter().limit == max(1, before // 2)


def test_the_retry_pause_is_taken_with_no_permit_held(
    clock: Clock, monkeypatch: pytest.MonkeyPatch
) -> None:
    held: list[int] = []
    original = clock.sleep

    def spy(seconds: float) -> None:
        held.append(module._limiter()._in_flight)
        original(seconds)

    monkeypatch.setattr(time, "sleep", spy)
    assert Host([MarketDataError("x"), "ok"]).fetch("AAPL") == "AAPL"
    assert held
    assert all(count == 0 for count in held[-1:])


def test_history_requests_have_their_own_permits() -> None:
    assert module._history_limiter() is not module._limiter()
    assert module._history_limiter().limit == 8


def test_history_requests_are_spaced_on_their_own(clock: Clock) -> None:
    _wait_for_history_slot()
    _wait_for_history_slot()
    assert clock.sleeps == [pytest.approx(0.1)]
    assert module._last_call is None


class History:
    @_for_history
    def fetch(self, symbol: str) -> str:
        return symbol


def test_a_rate_limit_on_history_leaves_the_other_permits_alone(clock: Clock) -> None:
    before = module._limiter().limit
    module._history_limiter().back_off()
    assert module._history_limiter().limit == 4
    assert module._limiter().limit == before
    assert History().fetch("AAPL") == "AAPL"
