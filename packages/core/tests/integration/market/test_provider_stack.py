"""Every kind of market data, asked for through the provider an application builds."""

from typing import Any

from equicast.market import (
    CompanyProfile,
    Fundamentals,
    Instrument,
    InstrumentDetails,
    MarketDataProvider,
    Officer,
    PriceBar,
)
from equicast.market._cache import CachedProvider

from .world import World


def test_the_factory_builds_a_cached_yahoo_provider(market: Any) -> None:
    assert isinstance(market, CachedProvider)
    assert type(market._provider).__name__ == "_YahooProvider"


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
