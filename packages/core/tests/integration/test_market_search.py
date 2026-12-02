"""MarketSearch over the real disk cache, the Screener's local data and the real metrics."""

from collections.abc import Iterator
from datetime import date
from pathlib import Path

import pytest
from equicast_market import Instrument, MarketDataError, Snapshot
from equicast_market.cache import CachedProvider
from equicast_screener import Listing, ScreenerStore, ScreenerSync

from equicast import MarketSearch, ValidationError
from equicast.models import InstrumentStats

from .conftest import FakeVendor, recent


@pytest.fixture
def cached(vendor: FakeVendor, tmp_path: Path) -> Iterator[CachedProvider]:
    provider = CachedProvider(vendor, tmp_path / "market-cache")  # type: ignore[arg-type]
    yield provider
    provider._cache.close()


@pytest.fixture
def local(tmp_path: Path) -> ScreenerStore:
    return ScreenerStore(tmp_path / "screener.db")


@pytest.fixture
def search(cached: CachedProvider, local: ScreenerStore) -> MarketSearch:
    return MarketSearch(cached, local)


def test_a_search_goes_to_the_vendor_once_and_is_then_cached(
    search: MarketSearch, vendor: FakeVendor
) -> None:
    first = search.search("apple")
    assert [i.symbol for i in first] == ["AAPL"]
    assert search.search("apple") == first
    assert search.search("  APPLE ") == first
    assert vendor.count("search") == 1


def test_the_cache_survives_a_new_search_object(vendor: FakeVendor, tmp_path: Path) -> None:
    directory = tmp_path / "market-cache"
    one = CachedProvider(vendor, directory)  # type: ignore[arg-type]
    MarketSearch(one).search("apple")
    one._cache.close()
    two = CachedProvider(vendor, directory)  # type: ignore[arg-type]
    assert MarketSearch(two).search("apple")[0].symbol == "AAPL"
    two._cache.close()
    assert vendor.count("search") == 1


def test_clear_cache_makes_the_next_search_ask_again_and_empties_the_local_data(
    search: MarketSearch, vendor: FakeVendor, local: ScreenerStore
) -> None:
    ScreenerSync(
        local,
        lambda s: [Snapshot("X", price=1.0)],
        lambda: [Listing("X", "Xylo", "EQUITY", "NMS", "us", "USD")],
    ).run()
    assert local.search("xylo", 5)
    search.search("apple")
    search.clear_cache()
    search.search("apple")
    assert vendor.count("search") == 2
    assert local.search("xylo", 5) == []


def test_when_the_vendor_is_down_the_local_data_answers(
    search: MarketSearch, vendor: FakeVendor, local: ScreenerStore
) -> None:
    ScreenerSync(
        local,
        lambda symbols: [Snapshot(s, price=1.0) for s in symbols],
        lambda: [Listing("VWRL.L", "Vanguard FTSE All-World UCITS ETF", "ETF", "LSE", "gb", "GBP")],
    ).run()
    vendor.offline = True
    found = search.search("vanguard")
    assert [(i.symbol, i.instrument_type, i.exchange) for i in found] == [("VWRL.L", "ETF", "LSE")]


def test_when_the_vendor_is_down_and_nothing_is_local_the_error_is_raised(
    search: MarketSearch, vendor: FakeVendor
) -> None:
    vendor.offline = True
    with pytest.raises(MarketDataError):
        search.search("apple")


def test_a_failed_search_is_not_cached(search: MarketSearch, vendor: FakeVendor) -> None:
    vendor.offline = True
    with pytest.raises(MarketDataError):
        search.search("apple")
    vendor.offline = False
    assert [i.symbol for i in search.search("apple")] == ["AAPL"]


def test_input_is_checked_before_the_vendor_is_asked(
    search: MarketSearch, vendor: FakeVendor
) -> None:
    for call in (
        lambda: search.search(""),
        lambda: search.search("x" * 51),
        lambda: search.search("apple", 0),
        lambda: search.details(""),
        lambda: search.news("AAPL", 0),
        lambda: search.dividends("AAPL", "US"),
        lambda: search.icon(""),
    ):
        with pytest.raises(ValidationError):
            call()
    assert vendor.calls == []


# --- the figures calculated from the history ------------------------------------------------------


def test_growth_is_calculated_from_the_cached_history(
    search: MarketSearch, vendor: FakeVendor
) -> None:
    growth = search.cagr("AAPL")
    assert growth[1] == pytest.approx(0.10, abs=0.005)
    assert any(value is not None for value in growth.values())
    search.cagr("AAPL")
    assert vendor.count("history") == 1


def test_a_window_longer_than_the_history_has_no_growth(search: MarketSearch) -> None:
    growth = search.cagr("AAPL")
    assert None in growth.values()
    assert search.cagr("NOPE") == dict.fromkeys(growth)


def test_the_key_figures_combine_the_vendor_and_the_history(search: MarketSearch) -> None:
    stats = search.stats("AAPL")
    assert isinstance(stats, InstrumentStats)
    assert stats.currency == "USD"
    assert stats.price == 200.0
    assert stats.pe_ratio == 25.0  # price over trailing eps, not the vendor's own ratio
    assert stats.dividend_yield == pytest.approx(0.005)
    assert stats.dividend_frequency is not None
    assert stats.volatility is not None
    assert stats.max_drawdown is not None
    assert stats.sharpe_ratio is not None
    assert (stats.day.low, stats.day.high) == (198.0, 202.0)  # type: ignore[union-attr]
    assert stats.year is not None
    assert stats.year.low <= stats.year.high


def test_the_figures_of_an_unknown_symbol_are_none(search: MarketSearch) -> None:
    assert search.stats("NOPE") is None


def test_the_figures_work_for_a_symbol_without_history(search: MarketSearch) -> None:
    stats = search.stats("VOD.L")
    assert stats is not None
    assert stats.price == 70.0
    assert stats.day is None
    assert stats.year is None


def test_buy_and_sell_pressure_comes_from_the_history(search: MarketSearch) -> None:
    pressure = search.pressure("AAPL")
    assert pressure is not None
    assert sum(pressure) == pytest.approx(1.0)
    assert search.pressure("NOPE") is None


# --- dividends ------------------------------------------------------------------------------------


def test_dividends_are_converted_at_the_rate_of_their_own_day(
    search: MarketSearch, vendor: FakeVendor
) -> None:
    from equicast_market import PriceBar

    vendor.history_by_symbol["USDGBP=X"] = [
        PriceBar(date(2025, 12, 1), 0.8, 0.8, 0.8, 0.8, 0),
        PriceBar(date(2026, 3, 1), 0.7, 0.7, 0.7, 0.7, 0),
    ]
    payments = search.dividends("AAPL", "GBP")
    assert [(p.date, p.currency, p.rate) for p in payments] == [
        (date(2026, 1, 15), "USD", 0.8),
        (date(2026, 4, 15), "USD", 0.7),
    ]
    assert [p.converted for p in payments] == pytest.approx([0.2, 0.182])


def test_pence_are_turned_into_pounds_before_converting(
    search: MarketSearch,
) -> None:
    [payment] = search.dividends("VOD.L", "GBP")
    assert (payment.amount, payment.currency, payment.rate, payment.converted) == (
        0.02,
        "GBP",
        1.0,
        0.02,
    )


def test_dividends_stay_unconverted_when_there_are_no_rates(search: MarketSearch) -> None:
    payments = search.dividends("AAPL", "GBP")
    assert all(p.converted is None and p.rate is None for p in payments)
    assert all(p.currency == "USD" for p in payments)


def test_a_symbol_without_dividends_has_an_empty_list(search: MarketSearch) -> None:
    assert search.dividends("NOPE", "GBP") == []


# --- news -----------------------------------------------------------------------------------------


def test_news_is_filtered_by_age_and_sorted_newest_first(
    search: MarketSearch, vendor: FakeVendor
) -> None:
    vendor.news_items = [
        recent(20, "old"),
        recent(1, "newest"),
        recent(40, "ancient"),
        recent(5, "mid"),
    ]
    assert [a.title for a in search.news("AAPL", 30)] == ["newest", "mid", "old"]
    assert [a.title for a in search.news("AAPL", 7)] == ["newest", "mid"]
    assert vendor.count("news") == 1  # both asked of the cache


# --- simple lookups -------------------------------------------------------------------------------


def test_the_simple_lookups_reach_the_vendor_through_the_cache(
    search: MarketSearch, vendor: FakeVendor
) -> None:
    assert search.details("AAPL").name == "Apple Inc."  # type: ignore[union-attr]
    assert search.details("NOPE") is None
    assert search.profile("AAPL").sector == "Technology"  # type: ignore[union-attr]
    assert search.quote("AAPL").price == 200.0  # type: ignore[union-attr]
    assert search.market_open("AAPL") is True
    assert search.icon("https://www.apple.com") == b"icon"
    assert search.lookup_website("AAPL") == "https://www.apple.com"
    assert len(search.history("AAPL")) > 1000
    assert len(search.lookup_history("AAPL")) <= 400
    assert search.events("AAPL")[0].ratio == 4.0  # type: ignore[union-attr]
    assert search.snapshots(["AAPL", "NOPE"])[0].symbol == "AAPL"
    search.details("AAPL")
    search.icon("https://www.apple.com")
    assert vendor.count("details") == 2  # the unknown symbol is never cached, the known one is
    assert vendor.count("icon") == 1


def test_an_instrument_found_by_search_can_be_looked_up_further(search: MarketSearch) -> None:
    [found] = search.search("apple")
    assert isinstance(found, Instrument)
    assert search.details(found.symbol) is not None
    assert search.icon(found.website) == b"icon"
