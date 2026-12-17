"""Spacing, locking and retries of Yahoo requests."""

import logging
import random
import threading
from itertools import pairwise
from typing import Any

import pytest

from equicast.errors import MarketDataError, RateLimitError
from equicast.market._settings import (
    _BASE_DELAY_SECONDS,
    _MAX_DELAY_SECONDS,
    _MAX_RETRIES,
    _MIN_INTERVAL_SECONDS,
)
from equicast.market.providers.yfinance import _pacing as module
from equicast.market.providers.yfinance._limiter import _Limiter
from equicast.market.providers.yfinance._pacing import _one_at_a_time, _wait_for_slot

from .clock import Clock

pytestmark = pytest.mark.usefixtures("clock")


def test_the_first_call_does_not_wait(clock: Clock) -> None:
    _wait_for_slot()
    assert clock.sleeps == []


def test_a_second_call_waits_out_the_interval(clock: Clock) -> None:
    _wait_for_slot()
    clock.now += 0.25
    _wait_for_slot()
    assert clock.sleeps == [pytest.approx(_MIN_INTERVAL_SECONDS - 0.25)]


def test_no_wait_after_the_interval_has_passed(clock: Clock) -> None:
    _wait_for_slot()
    clock.now += _MIN_INTERVAL_SECONDS + 1
    _wait_for_slot()
    assert clock.sleeps == []


def test_no_wait_exactly_at_the_interval(clock: Clock) -> None:
    _wait_for_slot()
    clock.now += _MIN_INTERVAL_SECONDS
    _wait_for_slot()
    assert clock.sleeps == []


def test_calls_start_at_least_an_interval_apart(clock: Clock) -> None:
    starts: list[float] = []
    for _ in range(4):
        _wait_for_slot()
        starts.append(clock.now)
    gaps = [b - a for a, b in pairwise(starts)]
    assert all(gap >= _MIN_INTERVAL_SECONDS - 1e-9 for gap in gaps)


class Host:
    """A class whose method is wrapped like the provider's."""

    def __init__(self, outcomes: list[Any]) -> None:
        self.outcomes = outcomes
        self.calls = 0

    @_one_at_a_time
    def fetch(self, symbol: str, extra: int = 0) -> str:
        """Fetch something."""
        self.calls += 1
        outcome = self.outcomes.pop(0)
        if isinstance(outcome, Exception):
            raise outcome
        return f"{outcome}:{symbol}:{extra}"


def test_the_wrapper_keeps_the_name_and_docstring() -> None:
    assert Host.fetch.__name__ == "fetch"
    assert Host.fetch.__doc__ == "Fetch something."


def test_arguments_and_result_are_passed_through() -> None:
    assert Host(["ok"]).fetch("AAPL", extra=3) == "ok:AAPL:3"


def test_a_failure_is_retried_and_then_succeeds(clock: Clock) -> None:
    host = Host([MarketDataError("x"), MarketDataError("x"), "ok"])
    assert host.fetch("AAPL") == "ok:AAPL:0"
    assert host.calls == 3


def test_retries_are_exhausted_after_the_maximum(clock: Clock) -> None:
    error = MarketDataError("down")
    host = Host([error] * (_MAX_RETRIES + 1) + ["never"])
    with pytest.raises(MarketDataError) as caught:
        host.fetch("AAPL")
    assert caught.value is error
    assert host.calls == _MAX_RETRIES + 1


def test_the_pauses_grow_exponentially_up_to_the_cap(clock: Clock) -> None:
    host = Host([MarketDataError("x")] * (_MAX_RETRIES + 1))
    with pytest.raises(MarketDataError):
        host.fetch("AAPL")
    backoffs = [s for s in clock.sleeps if s >= _BASE_DELAY_SECONDS]
    expected = [min(_MAX_DELAY_SECONDS, _BASE_DELAY_SECONDS * 2**a) for a in range(_MAX_RETRIES)]
    assert backoffs[: len(expected)] == expected


def test_the_pause_is_jittered(clock: Clock, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(random, "uniform", lambda low, high: 0.5)
    host = Host([MarketDataError("x"), "ok"])
    host.fetch("AAPL")
    assert _BASE_DELAY_SECONDS * 0.5 in clock.sleeps


def test_the_jitter_range_is_half_to_full(monkeypatch: pytest.MonkeyPatch) -> None:
    seen: list[tuple[float, float]] = []

    def uniform(low: float, high: float) -> float:
        seen.append((low, high))
        return 1.0

    monkeypatch.setattr(random, "uniform", uniform)
    Host([MarketDataError("x"), "ok"]).fetch("AAPL")
    assert seen == [(0.5, 1.0)]


def test_rate_limit_errors_are_retried_too(clock: Clock) -> None:
    host = Host([RateLimitError("slow"), "ok"])
    assert host.fetch("AAPL") == "ok:AAPL:0"


def test_other_exceptions_are_not_retried() -> None:
    host = Host([RuntimeError("bug"), "ok"])
    with pytest.raises(RuntimeError):
        host.fetch("AAPL")
    assert host.calls == 1


def test_every_attempt_waits_for_its_slot(clock: Clock) -> None:
    host = Host([MarketDataError("x"), "ok"])
    host.fetch("AAPL")
    assert module._last_call is not None


def test_retries_are_logged(clock: Clock, caplog: pytest.LogCaptureFixture) -> None:
    host = Host([MarketDataError("x")] * (_MAX_RETRIES + 1))
    with caplog.at_level(logging.WARNING, logger="equicast.market"), pytest.raises(MarketDataError):
        host.fetch("AAPL")
    levels = [record.levelno for record in caplog.records]
    assert levels == [logging.WARNING] * _MAX_RETRIES + [logging.ERROR]
    assert all("AAPL" in record.getMessage() for record in caplog.records)


def test_the_log_names_a_dash_without_a_text_argument(
    clock: Clock, caplog: pytest.LogCaptureFixture
) -> None:
    class Listy:
        @_one_at_a_time
        def fetch(self, symbols: list[str]) -> None:
            raise MarketDataError("x")

    with caplog.at_level(logging.WARNING, logger="equicast.market"), pytest.raises(MarketDataError):
        Listy().fetch(["A"])
    assert any("failed for -" in record.getMessage() for record in caplog.records)


def test_one_permit_runs_requests_one_at_a_time(monkeypatch: pytest.MonkeyPatch) -> None:
    one = _Limiter(1, 0, 0.0, 1)
    monkeypatch.setattr(module, "_limiter", lambda: one)
    running = 0
    peak = 0
    guard = threading.Lock()

    class Slow:
        @_one_at_a_time
        def fetch(self, symbol: str) -> str:
            nonlocal running, peak
            with guard:
                running += 1
                peak = max(peak, running)
            threading.Event().wait(0.01)
            with guard:
                running -= 1
            return symbol

    slow = Slow()
    results: list[str] = []
    threads = [threading.Thread(target=lambda s=s: results.append(slow.fetch(s))) for s in "ABCDE"]
    for thread in threads:
        thread.start()
    for thread in threads:
        thread.join()
    assert peak == 1
    assert sorted(results) == list("ABCDE")
