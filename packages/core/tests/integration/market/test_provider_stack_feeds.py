"""More provider stack tests: feeds."""

from datetime import date, datetime
from typing import Any

import pytest

from equicast.market import (
    Dividend,
    EarningsEvent,
    IntradayBar,
    IntradaySeries,
    NewsArticle,
    Quote,
    RatingEvent,
    SplitEvent,
)
from equicast.market.providers import Provider, create_provider

from .world import World


def test_dividends_are_listed_oldest_first(market: Any) -> None:
    dividends = market.dividends("AAPL")
    assert [d.amount for d in dividends] == [0.22, 0.24, 0.25, 0.25]
    assert all(isinstance(d, Dividend) and isinstance(d.date, date) for d in dividends)
    assert [d.date for d in dividends] == sorted(d.date for d in dividends)


def test_a_symbol_without_dividends_has_none(market: Any) -> None:
    assert market.dividends("SAP.DE") == []


def test_events_merge_earnings_ratings_and_splits_in_date_order(market: Any) -> None:
    events = market.events("AAPL")
    assert [type(e) for e in events] == [SplitEvent, EarningsEvent, RatingEvent]
    assert [e.date for e in events] == [date(2020, 8, 31), date(2026, 1, 30), date(2026, 2, 2)]
    assert events[0] == SplitEvent(date(2020, 8, 31), 4.0)
    assert events[1] == EarningsEvent(date(2026, 1, 30), 1.5, 1.6, 6.7)


def test_an_etf_has_no_earnings(market: Any, world: World) -> None:
    world.tickers["VTI"]["earnings"] = world.tickers["AAPL"]["earnings"]
    assert market.events("VTI") == []
    assert world.count("earnings", "VTI") == 0


def test_news_keeps_complete_articles_only(market: Any) -> None:
    assert market.news("AAPL") == [
        NewsArticle(
            title="Apple unveils new chip",
            publisher="Example News",
            url="https://news.example.com/apple-chip",
            published=datetime.fromisoformat("2026-03-02T14:30:00+00:00"),
            summary="A faster chip.",
            image="https://img.newsfeed.example/chip.jpg",
        )
    ]


def test_quote_from_the_vendor_info(market: Any) -> None:
    assert market.quote("AAPL") == Quote(200.5, 199.0, "USD")


def test_quote_falls_back_to_fast_info(market: Any) -> None:
    assert market.quote("SAP.DE") == Quote(151.5, 150.0, "EUR")


@pytest.mark.parametrize(
    ("symbol", "state"), [("AAPL", True), ("VTI", False), ("^FTSE", False), ("SAP.DE", None)]
)
def test_market_open(market: Any, symbol: str, state: bool | None) -> None:
    assert market.market_open(symbol) is state


def test_intraday_hourly_bars(market: Any) -> None:
    series = market.intraday("AAPL")
    assert isinstance(series, IntradaySeries)
    assert len(series.bars) == 7
    assert all(isinstance(bar, IntradayBar) for bar in series.bars)
    assert [bar.time for bar in series.bars] == sorted(bar.time for bar in series.bars)
    assert series.session_start is None


def test_intraday_rejects_an_unsupported_interval(market: Any) -> None:
    from equicast.errors import MarketDataError

    with pytest.raises(MarketDataError, match="unsupported intraday interval"):
        market.intraday("AAPL", "1d")


def test_create_provider_refuses_nothing_it_knows(world: World, tmp_path: Any) -> None:
    provider = create_provider(Provider.YAHOO_FINANCE, tmp_path / "c")
    assert provider is not None
    provider._cache._close()  # type: ignore[attr-defined]
