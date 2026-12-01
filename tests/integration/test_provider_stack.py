"""Every kind of market data, asked for through the provider an application builds."""

from datetime import date, datetime
from typing import Any

import pytest

from equicast_market import (
    CompanyProfile,
    Dividend,
    EarningsEvent,
    Fundamentals,
    Instrument,
    InstrumentDetails,
    IntradayBar,
    IntradaySeries,
    MarketDataProvider,
    NewsArticle,
    Officer,
    PriceBar,
    Quote,
    RatingEvent,
    SplitEvent,
)
from equicast_market.cache import CachedProvider
from equicast_market.providers import Provider, create_provider

from .conftest import World


def test_the_factory_builds_a_cached_yahoo_provider(market: Any) -> None:
    assert isinstance(market, CachedProvider)
    assert type(market._provider).__name__ == "YahooProvider"


def test_the_provider_offers_the_whole_interface(market: Any) -> None:
    import inspect

    wanted = {
        name
        for name, _ in inspect.getmembers(MarketDataProvider, inspect.isfunction)
        if name[0] != "_"
    }
    assert all(callable(getattr(market, name)) for name in wanted)


def test_search_finds_instruments_and_their_websites(market: Any) -> None:
    found = market.search("vanguard")
    assert found == [
        Instrument(
            "VTI",
            "Vanguard Total Stock Market ETF",
            "PCX",
            "Etf",
            "https://www.vanguard.com",
        )
    ]


def test_search_leaves_out_unsupported_types(market: Any) -> None:
    symbols = [instrument.symbol for instrument in market.search("a")]
    assert "AAPL240621C" not in symbols
    assert "AAPL" in symbols


def test_search_websites_cover_equities_funds_and_indexes(market: Any) -> None:
    websites = {i.symbol: i.website for i in market.search("")}
    assert websites["AAPL"] == "https://www.apple.com"
    assert websites["VTI"] == "https://www.vanguard.com"
    assert websites["^FTSE"] == "https://www.lseg.com"


def test_details_of_an_equity(market: Any) -> None:
    assert market.details("AAPL") == InstrumentDetails(
        symbol="AAPL",
        name="Apple Inc.",
        exchange="NMS",
        quote_type="EQUITY",
        isin="US0378331005",
        tax_domicile="US",
        website="https://www.apple.com",
    )


def test_details_of_a_fund_use_the_fund_family_website(market: Any) -> None:
    details = market.details("VTI")
    assert details is not None
    assert details.website == "https://www.vanguard.com"
    assert details.isin == "US9229087690"


def test_details_of_an_index_use_the_provider_website(market: Any) -> None:
    details = market.details("^FTSE")
    assert details is not None
    assert details.website == "https://www.lseg.com"
    assert details.isin == ""


def test_details_of_an_unknown_symbol_are_none(market: Any) -> None:
    assert market.details("NOPE") is None


def test_profile(market: Any) -> None:
    assert market.profile("AAPL") == CompanyProfile(
        description="Designs phones and computers.",
        sector="Technology",
        industry="Consumer Electronics",
        website="https://www.apple.com",
        address="One Apple Park Way, Cupertino, CA 95014",
        country="United States",
        employees=164000,
        first_trade_date="1980-12-12",
        ceos=(Officer("Tim Cook", "CEO & Director"),),
    )


def test_fundamentals(market: Any) -> None:
    fundamentals = market.fundamentals("AAPL")
    assert isinstance(fundamentals, Fundamentals)
    assert fundamentals.price == 200.5
    assert fundamentals.market_cap == 3.0e12
    assert fundamentals.trailing_pe == 33.4
    assert fundamentals.debt_to_equity == 1.5
    assert fundamentals.free_cash_flow_per_share == 25.0
    assert fundamentals.dividends_last_year == 3
    assert (fundamentals.day_low, fundamentals.day_high) == (198.0, 202.0)


def test_history_is_adjusted_daily_bars_oldest_first(market: Any, world: World) -> None:
    bars = market.history("AAPL")
    assert len(bars) == len(world.tickers["AAPL"]["daily"])
    assert all(isinstance(bar, PriceBar) for bar in bars)
    assert [bar.day for bar in bars] == sorted(bar.day for bar in bars)
    assert bars[0].close == 100.0
    assert bars[-1].close == 100.0 + len(bars) - 1
    assert all(bar.low <= bar.open <= bar.high for bar in bars)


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
    from equicast_market import MarketDataError

    with pytest.raises(MarketDataError, match="unsupported intraday interval"):
        market.intraday("AAPL", "1d")


def test_create_provider_refuses_nothing_it_knows(world: World, tmp_path: Any) -> None:
    provider = create_provider(Provider.YAHOO_FINANCE, tmp_path / "c")
    assert provider is not None
    provider._cache.close()  # type: ignore[attr-defined]
