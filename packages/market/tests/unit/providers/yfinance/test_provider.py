import logging
import random
import threading
import time
from collections.abc import Callable
from itertools import pairwise
from typing import Any

import pytest

from equicast_market import MarketDataError, RateLimitError
from equicast_market.config import (
    BASE_DELAY_SECONDS,
    MAX_DELAY_SECONDS,
    MAX_RETRIES,
    MIN_INTERVAL_SECONDS,
)
from equicast_market.providers.yfinance import provider as module
from equicast_market.providers.yfinance.provider import (
    YahooProvider,
    _one_at_a_time,
    _wait_for_slot,
)


class Clock:
    """A fake clock: ``sleep`` advances it, so throttling can be checked without waiting."""

    def __init__(self) -> None:
        self.now = 1000.0
        self.sleeps: list[float] = []

    def monotonic(self) -> float:
        return self.now

    def sleep(self, seconds: float) -> None:
        self.sleeps.append(seconds)
        self.now += seconds


@pytest.fixture(autouse=True)
def clock(monkeypatch: pytest.MonkeyPatch) -> Clock:
    fake = Clock()
    monkeypatch.setattr(time, "monotonic", fake.monotonic)
    monkeypatch.setattr(time, "sleep", fake.sleep)
    monkeypatch.setattr(random, "uniform", lambda low, high: 1.0)
    monkeypatch.setattr(module, "_last_call", None)
    return fake


# --- _wait_for_slot -----------------------------------------------------------------------------


def test_the_first_call_does_not_wait(clock: Clock) -> None:
    _wait_for_slot()
    assert clock.sleeps == []


def test_a_second_call_waits_out_the_interval(clock: Clock) -> None:
    _wait_for_slot()
    clock.now += 0.25
    _wait_for_slot()
    assert clock.sleeps == [pytest.approx(MIN_INTERVAL_SECONDS - 0.25)]


def test_no_wait_after_the_interval_has_passed(clock: Clock) -> None:
    _wait_for_slot()
    clock.now += MIN_INTERVAL_SECONDS + 1
    _wait_for_slot()
    assert clock.sleeps == []


def test_no_wait_exactly_at_the_interval(clock: Clock) -> None:
    _wait_for_slot()
    clock.now += MIN_INTERVAL_SECONDS
    _wait_for_slot()
    assert clock.sleeps == []


def test_calls_start_at_least_an_interval_apart(clock: Clock) -> None:
    starts: list[float] = []
    for _ in range(4):
        _wait_for_slot()
        starts.append(clock.now)
    gaps = [b - a for a, b in pairwise(starts)]
    assert all(gap >= MIN_INTERVAL_SECONDS - 1e-9 for gap in gaps)


# --- _one_at_a_time -----------------------------------------------------------------------------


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
    host = Host([error] * (MAX_RETRIES + 1) + ["never"])
    with pytest.raises(MarketDataError) as caught:
        host.fetch("AAPL")
    assert caught.value is error
    assert host.calls == MAX_RETRIES + 1


def test_the_pauses_grow_exponentially_up_to_the_cap(clock: Clock) -> None:
    host = Host([MarketDataError("x")] * (MAX_RETRIES + 1))
    with pytest.raises(MarketDataError):
        host.fetch("AAPL")
    backoffs = [s for s in clock.sleeps if s >= BASE_DELAY_SECONDS]
    expected = [min(MAX_DELAY_SECONDS, BASE_DELAY_SECONDS * 2**a) for a in range(MAX_RETRIES)]
    assert backoffs[: len(expected)] == expected


def test_the_pause_is_jittered(clock: Clock, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(random, "uniform", lambda low, high: 0.5)
    host = Host([MarketDataError("x"), "ok"])
    host.fetch("AAPL")
    assert BASE_DELAY_SECONDS * 0.5 in clock.sleeps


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
    host = Host([MarketDataError("x")] * (MAX_RETRIES + 1))
    with caplog.at_level(logging.WARNING, logger="equicast.market"), pytest.raises(MarketDataError):
        host.fetch("AAPL")
    levels = [record.levelno for record in caplog.records]
    assert levels == [logging.WARNING] * MAX_RETRIES + [logging.ERROR]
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


def test_requests_run_one_at_a_time() -> None:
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


# --- YahooProvider ------------------------------------------------------------------------------

THROTTLED: list[tuple[str, str, tuple[Any, ...], tuple[Any, ...]]] = [
    ("search", "search_instruments", ("apple", 5), ("apple", 5)),
    ("snapshots", "load_snapshots", (["A"],), (["A"],)),
    ("details", "load_details", ("A",), ("A",)),
    ("profile", "load_profile", ("A",), ("A",)),
    ("fundamentals", "load_fundamentals", ("A",), ("A",)),
    ("history", "load_history", ("A",), ("A",)),
    ("dividends", "load_dividends", ("A",), ("A",)),
    ("intraday", "load_intraday", ("A", "5m"), ("A", "5m")),
    ("news", "load_news", ("A",), ("A",)),
    ("events", "load_events", ("A",), ("A",)),
    ("quote", "load_quote", ("A",), ("A",)),
    ("market_open", "load_market_open", ("A",), ("A",)),
]
UNTHROTTLED: list[tuple[str, str, tuple[Any, ...]]] = [
    ("website", "load_website", ("A",)),
    ("recent_history", "load_recent_history", ("A", 1)),
    ("icon", "fetch_favicon", ("a.com",)),
]


LOADER_MODULES = {
    "search_instruments": "equicast_market.providers.yfinance.search",
    "load_snapshots": "equicast_market.providers.yfinance.snapshots",
    "load_details": "equicast_market.providers.yfinance.details",
    "load_profile": "equicast_market.providers.yfinance.profile",
    "load_fundamentals": "equicast_market.providers.yfinance.fundamentals",
    "load_history": "equicast_market.providers.yfinance.history",
    "load_dividends": "equicast_market.providers.yfinance.dividends",
    "load_intraday": "equicast_market.providers.yfinance.intraday",
    "load_news": "equicast_market.providers.yfinance.news",
    "load_events": "equicast_market.providers.yfinance.events",
    "load_quote": "equicast_market.providers.yfinance.quote",
    "load_market_open": "equicast_market.providers.yfinance.market_state",
    "load_website": "equicast_market.providers.yfinance.bulk",
    "load_recent_history": "equicast_market.providers.yfinance.bulk",
    "fetch_favicon": "equicast_market.icons",
}


def _patch_loader(monkeypatch: pytest.MonkeyPatch, name: str, fake: Callable[..., Any]) -> None:
    """Replace a loader where it is defined, since the provider imports it when a method runs."""
    monkeypatch.setattr(f"{LOADER_MODULES[name]}.{name}", fake)


def _stub(monkeypatch: pytest.MonkeyPatch, name: str, result: Any) -> list[tuple[Any, ...]]:
    calls: list[tuple[Any, ...]] = []

    def fake(*args: Any) -> Any:
        calls.append(args)
        if isinstance(result, Exception):
            raise result
        return result

    _patch_loader(monkeypatch, name, fake)
    return calls


@pytest.mark.parametrize(("method", "loader", "args", "forwarded"), THROTTLED)
def test_throttled_methods_call_their_loader(
    monkeypatch: pytest.MonkeyPatch,
    method: str,
    loader: str,
    args: tuple[Any, ...],
    forwarded: tuple[Any, ...],
) -> None:
    calls = _stub(monkeypatch, loader, "result")
    assert getattr(YahooProvider(), method)(*args) == "result"
    assert calls == [forwarded]


@pytest.mark.parametrize(("method", "loader", "args", "forwarded"), THROTTLED)
def test_throttled_methods_retry_failures(
    monkeypatch: pytest.MonkeyPatch,
    method: str,
    loader: str,
    args: tuple[Any, ...],
    forwarded: tuple[Any, ...],
) -> None:
    attempts = {"n": 0}

    def flaky(*a: Any) -> str:
        attempts["n"] += 1
        if attempts["n"] == 1:
            raise MarketDataError("x")
        return "ok"

    _patch_loader(monkeypatch, loader, flaky)
    assert getattr(YahooProvider(), method)(*args) == "ok"
    assert attempts["n"] == 2


@pytest.mark.parametrize(("method", "loader", "args"), UNTHROTTLED)
def test_bulk_methods_call_their_loader(
    monkeypatch: pytest.MonkeyPatch, method: str, loader: str, args: tuple[Any, ...]
) -> None:
    calls = _stub(monkeypatch, loader, "result")
    assert getattr(YahooProvider(), method)(*args) == "result"
    assert calls == [args]


@pytest.mark.parametrize(("method", "loader", "args"), UNTHROTTLED)
def test_bulk_methods_are_neither_throttled_nor_retried(
    monkeypatch: pytest.MonkeyPatch, clock: Clock, method: str, loader: str, args: tuple[Any, ...]
) -> None:
    calls = _stub(monkeypatch, loader, MarketDataError("x"))
    provider = YahooProvider()
    with pytest.raises(MarketDataError):
        getattr(provider, method)(*args)
    with pytest.raises(MarketDataError):
        getattr(provider, method)(*args)
    assert len(calls) == 2
    assert clock.sleeps == []


def test_default_arguments_are_forwarded(monkeypatch: pytest.MonkeyPatch) -> None:
    search = _stub(monkeypatch, "search_instruments", [])
    intraday = _stub(monkeypatch, "load_intraday", None)
    provider = YahooProvider()
    provider.search("apple")
    provider.intraday("AAPL")
    assert search == [("apple", 10)]
    assert intraday == [("AAPL", "1h")]


def test_throttled_calls_are_spaced_out(monkeypatch: pytest.MonkeyPatch, clock: Clock) -> None:
    _stub(monkeypatch, "load_quote", None)
    provider = YahooProvider()
    provider.quote("A")
    provider.quote("B")
    assert clock.sleeps == [pytest.approx(MIN_INTERVAL_SECONDS)]


def test_every_public_method_is_documented() -> None:
    methods: list[Callable[..., Any]] = [
        getattr(YahooProvider, name) for name in vars(YahooProvider) if not name.startswith("_")
    ]
    assert len(methods) == 16
    assert all(method.__doc__ for method in methods)


def test_the_provider_has_the_interface_of_the_protocol() -> None:
    import inspect

    from equicast_market import MarketDataProvider

    wanted = {
        n for n, _ in inspect.getmembers(MarketDataProvider, inspect.isfunction) if n[0] != "_"
    }
    found = {n for n, _ in inspect.getmembers(YahooProvider, inspect.isfunction) if n[0] != "_"}
    assert found == wanted
    for name in wanted:
        assert list(inspect.signature(getattr(YahooProvider, name)).parameters) == list(
            inspect.signature(getattr(MarketDataProvider, name)).parameters
        )
