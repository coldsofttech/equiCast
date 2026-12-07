"""More caching tests: retries."""

from collections.abc import Callable
from itertools import pairwise
from typing import Any

import pytest

from equicast_market import MarketDataError, RateLimitError
from equicast_market.config._settings import _MAX_RETRIES, _MIN_INTERVAL_SECONDS

from .world import Clock, World


def test_a_temporary_failure_is_retried(market: Any, world: World, clock: Clock) -> None:
    world.failures["history"] = 2
    assert len(market.history("AAPL")) > 0
    assert world.count("history", "AAPL") == 3
    assert len(clock.sleeps) >= 2


def test_a_lasting_outage_gives_up_after_the_retries(
    market: Any, world: World, clock: Clock
) -> None:
    world.outage = True
    with pytest.raises(MarketDataError, match="price history"):
        market.history("AAPL")
    assert world.count("history", "AAPL") == _MAX_RETRIES + 1
    assert len(clock.sleeps) >= _MAX_RETRIES


def test_failed_answers_are_not_cached(market: Any, world: World) -> None:
    world.failures["history"] = _MAX_RETRIES + 1
    with pytest.raises(MarketDataError):
        market.history("AAPL")
    assert len(market.history("AAPL")) > 0


def test_retries_wait_longer_each_time(market: Any, world: World, clock: Clock) -> None:
    world.failures["history"] = _MAX_RETRIES
    market.history("AAPL")
    pauses = [s for s in clock.sleeps if s >= 1.0]
    assert pauses == sorted(pauses)
    assert len(pauses) >= _MAX_RETRIES


def test_yahoo_requests_start_at_least_an_interval_apart(
    market: Any, world: World, clock: Clock
) -> None:
    started: list[float] = []
    real = world.module().Ticker

    class Spy(real):  # type: ignore[valid-type, misc]
        def get_news(self, count: int = 10) -> Any:
            started.append(clock.now)
            return super().get_news(count)

    import sys

    sys.modules["yfinance"].Ticker = Spy  # type: ignore[attr-defined]
    for symbol in ("AAPL", "VTI", "SAP.DE", "^FTSE"):
        market.news(symbol)
    gaps = [b - a for a, b in pairwise(started)]
    assert len(started) == 4
    assert all(gap >= _MIN_INTERVAL_SECONDS - 1e-9 for gap in gaps)


def test_a_rate_limit_from_the_bulk_endpoint_is_reported_as_one(market: Any, world: World) -> None:
    class YFRateLimitError(Exception):
        pass

    def limited(url: str, params: dict[str, Any]) -> Any:
        raise YFRateLimitError("Too Many Requests")

    world.raw_json = limited  # type: ignore[method-assign]
    with pytest.raises(RateLimitError):
        market.snapshots(["AAPL"])


def test_errors_are_market_data_errors_for_every_kind(market: Any, world: World) -> None:
    world.outage = True
    calls: tuple[Callable[[], Any], ...] = (
        lambda: market.search("apple"),
        lambda: market.details("AAPL"),
        lambda: market.profile("AAPL"),
        lambda: market.fundamentals("AAPL"),
        lambda: market.history("AAPL"),
        lambda: market.dividends("AAPL"),
        lambda: market.news("AAPL"),
        lambda: market.events("AAPL"),
        lambda: market.quote("AAPL"),
        lambda: market.market_open("AAPL"),
        lambda: market.intraday("AAPL"),
    )
    for call in calls:
        with pytest.raises(MarketDataError):
            call()
