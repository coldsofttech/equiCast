"""The disk cache and the Yahoo provider's throttling and retries, working together."""

from collections.abc import Callable
from itertools import pairwise
from typing import Any

import pytest

from equicast_market import MarketDataError, RateLimitError
from equicast_market.config import MAX_RETRIES, MIN_INTERVAL_SECONDS, CacheTtls

from .conftest import Clock, World

DAY = 24 * 60 * 60


def test_a_repeated_question_is_answered_from_the_cache(market: Any, world: World) -> None:
    first = market.details("AAPL")
    asked = world.count("info", "AAPL")
    assert market.details("AAPL") == first
    assert world.count("info", "AAPL") == asked


def test_each_kind_of_answer_is_cached(market: Any, world: World) -> None:
    calls: tuple[Callable[[], Any], ...] = (
        lambda: market.search("apple"),
        lambda: market.details("AAPL"),
        lambda: market.profile("AAPL"),
        lambda: market.fundamentals("AAPL"),
        lambda: market.history("AAPL"),
        lambda: market.dividends("AAPL"),
        lambda: market.news("AAPL"),
        lambda: market.events("AAPL"),
        lambda: market.market_open("AAPL"),
    )
    for call in calls:
        first = call()
        asked = len(world.requests)
        assert call() == first
        assert len(world.requests) == asked


def test_quote_and_intraday_are_never_cached(market: Any, world: World) -> None:
    market.quote("AAPL")
    market.quote("AAPL")
    market.intraday("AAPL")
    market.intraday("AAPL")
    assert world.count("intraday", "AAPL") == 2
    assert world.count("info", "AAPL") >= 2


def test_symbols_are_cached_independently_and_ignoring_case(market: Any, world: World) -> None:
    market.history("AAPL")
    market.history(" aapl ")
    assert world.count("history", "AAPL") == 1
    market.history("VTI")
    assert world.count("history", "VTI") == 1


def test_the_cache_survives_a_restart(make_market: Any, world: World) -> None:
    first = make_market()
    expected = first.profile("AAPL")
    first._cache.close()
    asked = len(world.requests)
    second = make_market()
    assert second.profile("AAPL") == expected
    assert len(world.requests) == asked


def test_entries_expire_after_their_time_to_live(
    make_market: Any, world: World, clock: Clock
) -> None:
    market = make_market(CacheTtls(news=15 * 60, history=DAY))
    market.news("AAPL")
    market.history("AAPL")
    clock.advance(16 * 60)
    market.news("AAPL")
    market.history("AAPL")
    assert world.count("news", "AAPL") == 2  # news is kept for fifteen minutes
    assert world.count("history", "AAPL") == 1  # history for a day
    clock.advance(DAY)
    market.history("AAPL")
    assert world.count("history", "AAPL") == 2


def test_market_open_is_kept_for_only_a_minute(market: Any, world: World, clock: Clock) -> None:
    market.market_open("AAPL")
    clock.advance(30)
    market.market_open("AAPL")
    assert world.count("info", "AAPL") == 1
    clock.advance(31)
    market.market_open("AAPL")
    assert world.count("info", "AAPL") == 2


def test_clear_makes_the_next_question_go_to_the_vendor(market: Any, world: World) -> None:
    market.history("AAPL")
    market.clear()
    market.history("AAPL")
    assert world.count("history", "AAPL") == 2


def test_empty_answers_are_not_cached(market: Any, world: World) -> None:
    assert market.dividends("SAP.DE") == []
    assert market.dividends("SAP.DE") == []
    assert world.count("dividends", "SAP.DE") == 2
    world.tickers["SAP.DE"]["dividends"] = world.tickers["AAPL"]["dividends"]
    assert len(market.dividends("SAP.DE")) == 4


def test_unknown_symbols_are_asked_about_again(market: Any, world: World) -> None:
    assert market.profile("NOPE") is None
    assert market.profile("NOPE") is None
    assert world.count("info", "NOPE") == 2


def test_a_cached_answer_is_still_served_while_the_vendor_is_down(
    market: Any, world: World
) -> None:
    expected = market.history("AAPL")
    world.outage = True
    assert market.history("AAPL") == expected
    with pytest.raises(MarketDataError):
        market.history("VTI")


# --- retries and spacing ------------------------------------------------------------------------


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
    assert world.count("history", "AAPL") == MAX_RETRIES + 1
    assert len(clock.sleeps) >= MAX_RETRIES


def test_failed_answers_are_not_cached(market: Any, world: World) -> None:
    world.failures["history"] = MAX_RETRIES + 1
    with pytest.raises(MarketDataError):
        market.history("AAPL")
    assert len(market.history("AAPL")) > 0


def test_retries_wait_longer_each_time(market: Any, world: World, clock: Clock) -> None:
    world.failures["history"] = MAX_RETRIES
    market.history("AAPL")
    pauses = [s for s in clock.sleeps if s >= 1.0]
    assert pauses == sorted(pauses)
    assert len(pauses) >= MAX_RETRIES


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
    assert all(gap >= MIN_INTERVAL_SECONDS - 1e-9 for gap in gaps)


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
