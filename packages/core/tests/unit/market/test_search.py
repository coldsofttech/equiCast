from __future__ import annotations

from datetime import UTC, date, datetime, timedelta
from pathlib import Path
from typing import Any

import pytest

import equicast.metrics
from equicast._config import _catalog as catalog
from equicast.errors import MarketDataError, ValidationError
from equicast.market import (
    CompanyProfile,
    Dividend,
    Fundamentals,
    FundFacts,
    Instrument,
    InstrumentDetails,
    IntradaySeries,
    MarketSearch,
    NewsArticle,
    PriceBar,
    Quote,
    SplitEvent,
    providers,
)
from equicast.market._analytics import _range
from equicast.market._cache import CachedProvider
from equicast.market._settings import CacheTtls
from equicast.market.providers import Provider
from equicast.models import DividendPayment, InstrumentStats, PriceRange
from equicast.screener import Listing, ScreenerStore, ScreenerSync

_LIMITS = catalog._section("market_limits", catalog._MARKET)
MAX_QUERY_LENGTH = _LIMITS["query_length"]
MAX_SYMBOL_LENGTH = _LIMITS["symbol_length"]
MAX_RESULTS = _LIMITS["results"]
MAX_WEBSITE_LENGTH = _LIMITS["website_length"]
MAX_NEWS_DAYS = _LIMITS["news_days"]
CACHE_TTLS = CacheTtls(**catalog._section("market_ttl_seconds", catalog._MARKET))


class FakeProvider:
    """Answers from ``results`` and records every call; a value that is an Exception is raised."""

    def __init__(self) -> None:
        self.calls: list[tuple[str, tuple[Any, ...]]] = []
        self.results: dict[str, Any] = {}
        self.history_by_symbol: dict[str, Any] = {}

    def _answer(self, name: str, *args: Any, default: Any = None) -> Any:
        self.calls.append((name, args))
        value = self.results.get(name, default)
        if isinstance(value, Exception):
            raise value
        return value

    def search(self, query: str, limit: int = 10) -> list[Instrument]:
        return self._answer("search", query, limit, default=[])  # type: ignore[no-any-return]

    def snapshots(self, symbols: list[str]) -> list[Any]:
        return self._answer("snapshots", symbols, default=[])  # type: ignore[no-any-return]

    def website(self, symbol: str) -> str:
        return self._answer("website", symbol, default="")  # type: ignore[no-any-return]

    def fund_facts(self, symbol: str) -> FundFacts:
        return self._answer("fund_facts", symbol, default=FundFacts())  # type: ignore[no-any-return]

    def recent_history(self, symbol: str, years: int = 1) -> list[PriceBar]:
        return self._answer("recent_history", symbol, default=[])  # type: ignore[no-any-return]

    def details(self, symbol: str) -> InstrumentDetails | None:
        return self._answer("details", symbol)  # type: ignore[no-any-return]

    def profile(self, symbol: str) -> CompanyProfile | None:
        return self._answer("profile", symbol)  # type: ignore[no-any-return]

    def fundamentals(self, symbol: str) -> Fundamentals | None:
        return self._answer("fundamentals", symbol)  # type: ignore[no-any-return]

    def history(self, symbol: str) -> list[PriceBar]:
        if symbol in self.history_by_symbol:
            self.calls.append(("history", (symbol,)))
            value = self.history_by_symbol[symbol]
            if isinstance(value, Exception):
                raise value
            return value  # type: ignore[no-any-return]
        return self._answer("history", symbol, default=[])  # type: ignore[no-any-return]

    def dividends(self, symbol: str) -> list[Dividend]:
        return self._answer("dividends", symbol, default=[])  # type: ignore[no-any-return]

    def ex_dividend(self, symbol: str) -> str:
        return self._answer("ex_dividend", symbol, default="")  # type: ignore[no-any-return]

    def intraday(self, symbol: str, interval: str = "1h") -> IntradaySeries:
        return self._answer("intraday", symbol, interval, default=IntradaySeries())  # type: ignore[no-any-return]

    def news(self, symbol: str) -> list[NewsArticle]:
        return self._answer("news", symbol, default=[])  # type: ignore[no-any-return]

    def events(self, symbol: str) -> list[Any]:
        return self._answer("events", symbol, default=[])  # type: ignore[no-any-return]

    def quote(self, symbol: str) -> Quote | None:
        return self._answer("quote", symbol)  # type: ignore[no-any-return]

    def market_open(self, symbol: str) -> bool | None:
        return self._answer("market_open", symbol)  # type: ignore[no-any-return]

    def icon(self, website: str) -> bytes | None:
        return self._answer("icon", website)  # type: ignore[no-any-return]

    def called(self, name: str) -> list[tuple[Any, ...]]:
        return [args for called, args in self.calls if called == name]


@pytest.fixture
def vendor() -> FakeProvider:
    return FakeProvider()


@pytest.fixture
def search(vendor: FakeProvider) -> MarketSearch:
    return MarketSearch(vendor)


def bar(day: date, close: float, **fields: float) -> PriceBar:
    return PriceBar(
        day,
        fields.get("open", close),
        fields.get("high", close),
        fields.get("low", close),
        close,
        fields.get("volume", 100.0),
    )


DAY = date(2026, 3, 2)


# --- configuration ------------------------------------------------------------------------------


def test_limits_come_from_the_configuration() -> None:
    assert MAX_QUERY_LENGTH == 50
    assert MAX_SYMBOL_LENGTH == 20
    assert MAX_RESULTS == 25
    assert MAX_WEBSITE_LENGTH == 253
    assert MAX_NEWS_DAYS == 365


def test_the_cache_times_come_from_the_configuration() -> None:
    assert CACHE_TTLS.news == 900
    assert CACHE_TTLS.market_open == 60
    assert CACHE_TTLS.search == 86_400


# --- _range -------------------------------------------------------------------------------------


@pytest.mark.parametrize(
    ("low", "high", "expected"),
    [
        (1.0, 2.0, PriceRange(1.0, 2.0)),
        (2.0, 2.0, PriceRange(2.0, 2.0)),
        (0.0, 5.0, PriceRange(0.0, 5.0)),
    ],
)
def test_range_of_a_valid_pair(low: float, high: float, expected: PriceRange) -> None:
    assert _range(low, high) == expected


@pytest.mark.parametrize(("low", "high"), [(None, 2.0), (1.0, None), (None, None), (3.0, 2.0)])
def test_range_without_a_valid_pair(low: float | None, high: float | None) -> None:
    assert _range(low, high) is None


# --- construction and cache ---------------------------------------------------------------------


def test_for_provider_builds_a_cached_provider(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    seen: list[tuple[Any, ...]] = []

    def fake_create(provider: Provider, directory: Path, ttls: Any) -> FakeProvider:
        seen.append((provider, directory, ttls))
        return FakeProvider()

    monkeypatch.setattr(providers, "create_provider", fake_create)
    built = MarketSearch.for_provider(Provider.YAHOO_FINANCE, tmp_path / "cache")
    assert isinstance(built, MarketSearch)
    assert seen == [(Provider.YAHOO_FINANCE, tmp_path / "cache", CACHE_TTLS)]


def test_for_provider_passes_the_local_store_on(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr(providers, "create_provider", lambda *a, **k: FakeProvider())
    store = ScreenerStore(tmp_path / "s.db")
    assert MarketSearch.for_provider(Provider.YAHOO_FINANCE, tmp_path, store)._local is store


def test_clear_cache_clears_a_cached_provider_and_the_local_store(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    cleared: list[str] = []

    class Cached(CachedProvider):
        def __init__(self) -> None:
            pass

        def clear(self) -> None:
            cleared.append("provider")

    class Local:
        def clear(self) -> None:
            cleared.append("local")

    MarketSearch(Cached(), Local()).clear_cache()  # type: ignore[arg-type]
    assert cleared == ["provider", "local"]


def test_clear_cache_ignores_a_provider_without_a_cache(vendor: FakeProvider) -> None:
    MarketSearch(vendor).clear_cache()
    assert vendor.calls == []


# --- search -------------------------------------------------------------------------------------


def test_search_returns_the_vendors_matches(search: MarketSearch, vendor: FakeProvider) -> None:
    found = [Instrument("AAPL", "Apple Inc.")]
    vendor.results["search"] = found
    assert search.search("apple") == found
    assert vendor.called("search") == [("apple", 10)]


def test_search_strips_the_query_and_passes_the_limit(
    search: MarketSearch, vendor: FakeProvider
) -> None:
    search.search("  apple  ", 5)
    assert vendor.called("search") == [("apple", 5)]


@pytest.mark.parametrize("query", ["", "   ", "\t"])
def test_search_refuses_an_empty_query(
    search: MarketSearch, vendor: FakeProvider, query: str
) -> None:
    with pytest.raises(ValidationError, match="query must not be empty"):
        search.search(query)
    assert vendor.calls == []


def test_search_refuses_a_long_query_but_not_one_of_the_limit(
    search: MarketSearch, vendor: FakeProvider
) -> None:
    search.search("q" * MAX_QUERY_LENGTH)
    with pytest.raises(ValidationError, match="at most 50"):
        search.search("q" * (MAX_QUERY_LENGTH + 1))


@pytest.mark.parametrize("limit", [0, -1, MAX_RESULTS + 1])
def test_search_refuses_a_limit_out_of_range(search: MarketSearch, limit: int) -> None:
    with pytest.raises(ValidationError, match="limit must be between 1 and 25"):
        search.search("apple", limit)


@pytest.mark.parametrize("limit", [1, MAX_RESULTS])
def test_search_accepts_the_edges_of_the_limit(search: MarketSearch, limit: int) -> None:
    search.search("apple", limit)


def test_search_raises_a_vendor_failure_without_a_local_store(
    search: MarketSearch, vendor: FakeProvider
) -> None:
    vendor.results["search"] = MarketDataError("offline")
    with pytest.raises(MarketDataError, match="offline"):
        search.search("apple")


def test_search_with_no_matches_and_no_failure_returns_an_empty_list(
    tmp_path: Path, vendor: FakeProvider
) -> None:
    local = ScreenerStore(tmp_path / "s.db")
    assert MarketSearch(vendor, local).search("nothing") == []


def test_the_vendor_wins_over_the_local_store(tmp_path: Path, vendor: FakeProvider) -> None:
    local = ScreenerStore(tmp_path / "s.db")
    ScreenerSync(
        local, lambda s: [], lambda: [Listing("AAPL", "Apple Inc.", "EQUITY", "NMS", "us", "USD")]
    ).run()
    vendor.results["search"] = [Instrument("AAPL", "From vendor")]
    [found] = MarketSearch(vendor, local).search("apple")
    assert found.name == "From vendor"


def test_local_matches_show_the_friendly_type_names(tmp_path: Path, vendor: FakeProvider) -> None:
    local = ScreenerStore(tmp_path / "s.db")
    listings = [
        Listing("AAA", "Alpha Equity", "EQUITY", "NMS", "us", "USD"),
        Listing("AAB", "Alpha Fund", "MUTUALFUND", "NMS", "us", "USD"),
        Listing("AAC", "Alpha Index", "INDEX", "NMS", "us", "USD"),
        Listing("AAD", "Alpha Odd", "WARRANT", "NMS", "us", "USD"),
    ]
    ScreenerSync(local, lambda s: [], lambda: listings).run()
    found = MarketSearch(vendor, local).search("alpha")
    assert {i.symbol: i.instrument_type for i in found} == {
        "AAA": "Equity",
        "AAB": "Mutual Fund",
        "AAC": "Index",
        "AAD": "WARRANT",
    }
    assert all(i.exchange == "NMS" for i in found)


# --- the simple lookups -------------------------------------------------------------------------

SYMBOL_METHODS: list[tuple[str, tuple[Any, ...], str, tuple[Any, ...], Any]] = [
    ("lookup_website", (), "website", (), "https://x.example"),
    ("lookup_fund_facts", (), "fund_facts", (), FundFacts()),
    ("lookup_history", (), "recent_history", (), [bar(DAY, 1.0)]),
    ("details", (), "details", (), InstrumentDetails("AAPL")),
    ("history", (), "history", (), [bar(DAY, 1.0)]),
    ("profile", (), "profile", (), CompanyProfile(sector="Tech")),
    ("events", (), "events", (), [SplitEvent(DAY, 4.0)]),
    ("quote", (), "quote", (), Quote(1.0)),
    ("market_open", (), "market_open", (), True),
]


@pytest.mark.parametrize(
    ("method", "extra", "vendor_method", "vendor_extra", "value"), SYMBOL_METHODS
)
def test_symbol_lookups_forward_to_the_vendor(
    search: MarketSearch,
    vendor: FakeProvider,
    method: str,
    extra: tuple[Any, ...],
    vendor_method: str,
    vendor_extra: tuple[Any, ...],
    value: Any,
) -> None:
    vendor.results[vendor_method] = value
    assert getattr(search, method)(" AAPL ", *extra) == value
    assert vendor.called(vendor_method) == [("AAPL", *vendor_extra)]


@pytest.mark.parametrize(
    ("method", "extra", "vendor_method", "vendor_extra", "value"), SYMBOL_METHODS
)
@pytest.mark.parametrize("symbol", ["", "   ", "S" * (MAX_SYMBOL_LENGTH + 1)])
def test_symbol_lookups_refuse_a_bad_symbol(
    search: MarketSearch,
    vendor: FakeProvider,
    method: str,
    extra: tuple[Any, ...],
    vendor_method: str,
    vendor_extra: tuple[Any, ...],
    value: Any,
    symbol: str,
) -> None:
    with pytest.raises(ValidationError, match="symbol must be between 1 and 20"):
        getattr(search, method)(symbol, *extra)
    assert vendor.calls == []


@pytest.mark.parametrize(
    ("method", "extra", "vendor_method", "vendor_extra", "value"), SYMBOL_METHODS
)
def test_symbol_lookups_accept_a_symbol_of_the_limit(
    search: MarketSearch,
    vendor: FakeProvider,
    method: str,
    extra: tuple[Any, ...],
    vendor_method: str,
    vendor_extra: tuple[Any, ...],
    value: Any,
) -> None:
    getattr(search, method)("S" * MAX_SYMBOL_LENGTH, *extra)
    assert len(vendor.called(vendor_method)) == 1


@pytest.mark.parametrize(
    ("method", "extra", "vendor_method", "vendor_extra", "value"), SYMBOL_METHODS
)
def test_vendor_failures_pass_through(
    search: MarketSearch,
    vendor: FakeProvider,
    method: str,
    extra: tuple[Any, ...],
    vendor_method: str,
    vendor_extra: tuple[Any, ...],
    value: Any,
) -> None:
    vendor.results[vendor_method] = MarketDataError("offline")
    with pytest.raises(MarketDataError, match="offline"):
        getattr(search, method)("AAPL", *extra)


def test_snapshots_go_straight_to_the_vendor(search: MarketSearch, vendor: FakeProvider) -> None:
    vendor.results["snapshots"] = ["a", "b"]
    assert search.snapshots(["AAPL", "MSFT"]) == ["a", "b"]  # type: ignore[comparison-overlap]
    assert vendor.called("snapshots") == [(["AAPL", "MSFT"],)]


def test_intraday_forwards_the_interval(search: MarketSearch, vendor: FakeProvider) -> None:
    series = IntradaySeries()
    vendor.results["intraday"] = series
    assert search.intraday(" AAPL ", "5m") is series
    search.intraday("AAPL")
    assert vendor.called("intraday") == [("AAPL", "5m"), ("AAPL", "1h")]


@pytest.mark.parametrize("symbol", ["", "S" * 21])
def test_intraday_refuses_a_bad_symbol(search: MarketSearch, symbol: str) -> None:
    with pytest.raises(ValidationError):
        search.intraday(symbol)


# --- icon ---------------------------------------------------------------------------------------


def test_icon_forwards_the_stripped_website(search: MarketSearch, vendor: FakeProvider) -> None:
    vendor.results["icon"] = b"png"
    assert search.icon("  https://www.apple.com ") == b"png"
    assert vendor.called("icon") == [("https://www.apple.com",)]


@pytest.mark.parametrize("website", ["", "  ", "w" * (MAX_WEBSITE_LENGTH + 1)])
def test_icon_refuses_a_bad_website(
    search: MarketSearch, vendor: FakeProvider, website: str
) -> None:
    with pytest.raises(ValidationError, match="website must be between 1 and 253"):
        search.icon(website)
    assert vendor.calls == []


def test_icon_accepts_a_website_of_the_limit(search: MarketSearch) -> None:
    search.icon("w" * MAX_WEBSITE_LENGTH)


def test_icon_returns_none_when_there_is_none(search: MarketSearch) -> None:
    assert search.icon("https://x.example") is None


# --- cagr and pressure --------------------------------------------------------------------------


def test_cagr_calculates_every_window(
    search: MarketSearch, vendor: FakeProvider, monkeypatch: pytest.MonkeyPatch
) -> None:
    prices = [bar(DAY, 1.0), bar(DAY + timedelta(days=1), 2.0)]
    vendor.results["history"] = prices
    seen: list[tuple[int, list[PriceBar]]] = []

    class FakeCagr:
        def __init__(self, years: int) -> None:
            self.years = years

        def calculate(self, bars: list[PriceBar]) -> float | None:
            seen.append((self.years, bars))
            return None if self.years == 10 else self.years / 100

    monkeypatch.setattr(equicast.metrics, "CAGR", FakeCagr)
    monkeypatch.setattr(equicast.metrics, "CAGR_YEARS", (1, 5, 10))
    assert search.cagr(" AAPL ") == {1: 0.01, 5: 0.05, 10: None}
    assert [years for years, _ in seen] == [1, 5, 10]
    assert all(bars is prices for _, bars in seen)
    assert vendor.called("history") == [("AAPL",)]


def test_cagr_uses_the_real_windows(search: MarketSearch, vendor: FakeProvider) -> None:
    from equicast.metrics import CAGR_YEARS

    assert set(search.cagr("AAPL")) == set(CAGR_YEARS)


@pytest.mark.parametrize("symbol", ["", "S" * 21])
def test_cagr_refuses_a_bad_symbol(search: MarketSearch, symbol: str) -> None:
    with pytest.raises(ValidationError):
        search.cagr(symbol)


def test_pressure_uses_the_vendor_history(
    search: MarketSearch, vendor: FakeProvider, monkeypatch: pytest.MonkeyPatch
) -> None:
    prices = [bar(DAY, 1.0)]
    vendor.results["history"] = prices
    received: list[Any] = []

    class FakePressure:
        def calculate(self, bars: list[PriceBar]) -> tuple[float, float]:
            received.append(bars)
            return (0.6, 0.4)

    monkeypatch.setattr(equicast.metrics, "BuySellPressure", FakePressure)
    assert search.pressure(" AAPL ") == (0.6, 0.4)
    assert received == [prices]


def test_pressure_is_none_without_enough_history(search: MarketSearch) -> None:
    assert search.pressure("AAPL") is None


@pytest.mark.parametrize("symbol", ["", "S" * 21])
def test_pressure_refuses_a_bad_symbol(search: MarketSearch, symbol: str) -> None:
    with pytest.raises(ValidationError):
        search.pressure(symbol)


# --- news ---------------------------------------------------------------------------------------


def article(title: str, age: timedelta, **fields: Any) -> NewsArticle:
    return NewsArticle(
        title, "Publisher", f"https://x.example/{title}", datetime.now(UTC) - age, **fields
    )


def test_news_keeps_recent_articles_newest_first(
    search: MarketSearch, vendor: FakeProvider
) -> None:
    vendor.results["news"] = [
        article("old", timedelta(days=40)),
        article("middle", timedelta(days=5)),
        article("newest", timedelta(hours=1)),
        article("recent", timedelta(days=2)),
    ]
    assert [a.title for a in search.news("AAPL")] == ["newest", "recent", "middle"]


def test_news_window_follows_the_days_argument(search: MarketSearch, vendor: FakeProvider) -> None:
    vendor.results["news"] = [
        article("a", timedelta(days=1)),
        article("b", timedelta(days=6)),
        article("c", timedelta(days=10)),
    ]
    assert [a.title for a in search.news("AAPL", 7)] == ["a", "b"]
    assert [a.title for a in search.news("AAPL", 2)] == ["a"]


def test_news_handles_dates_in_other_time_zones(search: MarketSearch, vendor: FakeProvider) -> None:
    from datetime import timezone

    zone = timezone(timedelta(hours=9))
    vendor.results["news"] = [
        NewsArticle("t", "p", "https://x.example/t", datetime.now(zone) - timedelta(days=1))
    ]
    assert len(search.news("AAPL", 7)) == 1


def test_news_with_nothing_is_an_empty_list(search: MarketSearch) -> None:
    assert search.news("AAPL") == []


def test_news_strips_the_symbol(search: MarketSearch, vendor: FakeProvider) -> None:
    search.news(" AAPL ")
    assert vendor.called("news") == [("AAPL",)]


@pytest.mark.parametrize("days", [0, -1, MAX_NEWS_DAYS + 1])
def test_news_refuses_days_out_of_range(
    search: MarketSearch, vendor: FakeProvider, days: int
) -> None:
    with pytest.raises(ValidationError, match="days must be between 1 and 365"):
        search.news("AAPL", days)
    assert vendor.calls == []


@pytest.mark.parametrize("days", [1, MAX_NEWS_DAYS])
def test_news_accepts_the_edges_of_the_days(search: MarketSearch, days: int) -> None:
    search.news("AAPL", days)


@pytest.mark.parametrize("symbol", ["", "S" * 21])
def test_news_refuses_a_bad_symbol(search: MarketSearch, symbol: str) -> None:
    with pytest.raises(ValidationError):
        search.news(symbol)


# --- dividends ----------------------------------------------------------------------------------


def _rates(*pairs: tuple[date, float]) -> list[PriceBar]:
    return [bar(day, close) for day, close in pairs]


def test_dividends_without_payments_is_empty_and_asks_nothing_more(
    search: MarketSearch, vendor: FakeProvider
) -> None:
    assert search.dividends("AAPL", "GBP") == []
    assert vendor.called("fundamentals") == []


def test_dividends_in_the_same_currency_are_unconverted_at_a_rate_of_one(
    search: MarketSearch, vendor: FakeProvider
) -> None:
    vendor.results["dividends"] = [Dividend(DAY, 0.5)]
    vendor.results["fundamentals"] = Fundamentals(currency="USD")
    assert search.dividends("AAPL", "usd") == [DividendPayment(DAY, 0.5, "USD", 0.5, 1.0)]
    assert vendor.called("history") == []


def test_dividends_are_converted_at_the_rate_of_their_day(
    search: MarketSearch, vendor: FakeProvider
) -> None:
    vendor.results["dividends"] = [
        Dividend(date(2026, 1, 15), 1.0),
        Dividend(date(2026, 2, 15), 2.0),
        Dividend(date(2026, 3, 15), 3.0),
    ]
    vendor.results["fundamentals"] = Fundamentals(currency="USD")
    vendor.history_by_symbol["USDGBP=X"] = _rates(
        (date(2026, 1, 1), 0.8), (date(2026, 2, 1), 0.7), (date(2026, 3, 1), 0.6)
    )
    payments = search.dividends("AAPL", "GBP")
    assert [p.rate for p in payments] == [0.8, 0.7, 0.6]
    assert [p.converted for p in payments] == pytest.approx([0.8, 1.4, 1.8])
    assert all(p.currency == "USD" for p in payments)
    assert vendor.called("history") == [("USDGBP=X",)]


def test_a_payment_on_the_day_of_a_rate_uses_that_rate(
    search: MarketSearch, vendor: FakeProvider
) -> None:
    vendor.results["dividends"] = [Dividend(date(2026, 2, 1), 1.0)]
    vendor.results["fundamentals"] = Fundamentals(currency="USD")
    vendor.history_by_symbol["USDGBP=X"] = _rates((date(2026, 1, 1), 0.8), (date(2026, 2, 1), 0.7))
    assert search.dividends("AAPL", "GBP")[0].rate == 0.7


def test_a_payment_older_than_the_rates_uses_the_first_rate(
    search: MarketSearch, vendor: FakeProvider
) -> None:
    vendor.results["dividends"] = [Dividend(date(2000, 1, 1), 1.0)]
    vendor.results["fundamentals"] = Fundamentals(currency="USD")
    vendor.history_by_symbol["USDGBP=X"] = _rates((date(2026, 1, 1), 0.8))
    assert search.dividends("AAPL", "GBP")[0].rate == 0.8


def test_a_payment_newer_than_the_rates_uses_the_last_rate(
    search: MarketSearch, vendor: FakeProvider
) -> None:
    vendor.results["dividends"] = [Dividend(date(2030, 1, 1), 1.0)]
    vendor.results["fundamentals"] = Fundamentals(currency="USD")
    vendor.history_by_symbol["USDGBP=X"] = _rates((date(2026, 1, 1), 0.8), (date(2026, 2, 1), 0.7))
    assert search.dividends("AAPL", "GBP")[0].rate == 0.7


@pytest.mark.parametrize(
    ("quoted", "main", "divisor"), [("GBp", "GBP", 100), ("GBX", "GBP", 100), ("ZAc", "ZAR", 100)]
)
def test_amounts_quoted_in_a_minor_unit_are_scaled_to_the_main_unit(
    search: MarketSearch, vendor: FakeProvider, quoted: str, main: str, divisor: int
) -> None:
    vendor.results["dividends"] = [Dividend(DAY, 50.0)]
    vendor.results["fundamentals"] = Fundamentals(currency=quoted)
    [payment] = search.dividends("VOD.L", main)
    assert payment.amount == 50.0 / divisor
    assert payment.currency == main
    assert payment.converted == 50.0 / divisor
    assert payment.rate == 1.0


def test_minor_units_convert_after_scaling(search: MarketSearch, vendor: FakeProvider) -> None:
    vendor.results["dividends"] = [Dividend(DAY, 50.0)]
    vendor.results["fundamentals"] = Fundamentals(currency="GBp")
    vendor.history_by_symbol["GBPUSD=X"] = _rates((date(2026, 1, 1), 1.25))
    [payment] = search.dividends("VOD.L", "USD")
    assert (payment.amount, payment.rate, payment.converted) == (0.5, 1.25, 0.625)


def test_the_target_currency_is_cleaned(search: MarketSearch, vendor: FakeProvider) -> None:
    vendor.results["dividends"] = [Dividend(DAY, 1.0)]
    vendor.results["fundamentals"] = Fundamentals(currency="USD")
    assert search.dividends("AAPL", " usd ")[0].converted == 1.0


def test_an_unknown_security_currency_leaves_amounts_unconverted(
    search: MarketSearch, vendor: FakeProvider
) -> None:
    vendor.results["dividends"] = [Dividend(DAY, 1.0)]
    vendor.results["fundamentals"] = None
    assert search.dividends("AAPL", "GBP") == [DividendPayment(DAY, 1.0, None, None, None)]
    assert vendor.called("history") == []


def test_an_empty_currency_leaves_amounts_unconverted(
    search: MarketSearch, vendor: FakeProvider
) -> None:
    vendor.results["dividends"] = [Dividend(DAY, 1.0)]
    vendor.results["fundamentals"] = Fundamentals(currency="")
    assert search.dividends("AAPL", "GBP")[0].converted is None


def test_missing_rates_leave_amounts_unconverted(
    search: MarketSearch, vendor: FakeProvider
) -> None:
    vendor.results["dividends"] = [Dividend(DAY, 1.0)]
    vendor.results["fundamentals"] = Fundamentals(currency="USD")
    [payment] = search.dividends("AAPL", "GBP")
    assert (payment.amount, payment.currency) == (1.0, "USD")
    assert (payment.converted, payment.rate) == (None, None)


def test_a_failing_rate_lookup_leaves_amounts_unconverted_and_is_logged(
    search: MarketSearch, vendor: FakeProvider, caplog: pytest.LogCaptureFixture
) -> None:
    import logging

    vendor.results["dividends"] = [Dividend(DAY, 1.0)]
    vendor.results["fundamentals"] = Fundamentals(currency="USD")
    vendor.history_by_symbol["USDGBP=X"] = MarketDataError("no rates")
    with caplog.at_level(logging.WARNING, logger="equicast.core"):
        [payment] = search.dividends("AAPL", "GBP")
    assert payment.converted is None
    assert "no USD to GBP rate" in caplog.text


@pytest.mark.parametrize("currency", ["", "US", "USDD", "12$", "us1"])
def test_dividends_refuse_a_bad_currency(
    search: MarketSearch, vendor: FakeProvider, currency: str
) -> None:
    with pytest.raises(ValidationError, match="3-letter code"):
        search.dividends("AAPL", currency)
    assert vendor.calls == []


@pytest.mark.parametrize("symbol", ["", "S" * 21])
def test_dividends_refuse_a_bad_symbol(search: MarketSearch, symbol: str) -> None:
    with pytest.raises(ValidationError, match="symbol must be between"):
        search.dividends(symbol, "GBP")


def test_dividend_failures_from_the_vendor_pass_through(
    search: MarketSearch, vendor: FakeProvider
) -> None:
    vendor.results["dividends"] = MarketDataError("offline")
    with pytest.raises(MarketDataError):
        search.dividends("AAPL", "GBP")


def test_payments_keep_the_vendors_order(search: MarketSearch, vendor: FakeProvider) -> None:
    vendor.results["dividends"] = [Dividend(date(2025, 1, 1), 1.0), Dividend(date(2026, 1, 1), 2.0)]
    vendor.results["fundamentals"] = Fundamentals(currency="USD")
    assert [p.date for p in search.dividends("AAPL", "USD")] == [date(2025, 1, 1), date(2026, 1, 1)]


# --- stats --------------------------------------------------------------------------------------


class FakeMetric:
    """Stands in for a metric class: records the bars and returns a fixed answer."""

    answer: Any = None
    seen: list[Any]

    def __init__(self, *args: Any) -> None:
        pass

    def calculate(self, bars: Any) -> Any:
        type(self).seen.append(bars)
        return type(self).answer


def metric(answer: Any) -> type[FakeMetric]:
    return type("Metric", (FakeMetric,), {"answer": answer, "seen": []})


@pytest.fixture
def metrics(monkeypatch: pytest.MonkeyPatch) -> dict[str, type[FakeMetric]]:
    fakes = {
        "AnnualizedVolatility": metric(0.2),
        "SharpeRatio": metric(1.1),
        "MaxDrawdown": metric(-0.3),
        "TrailingRange": metric((90.0, 120.0)),
        "DividendFrequency": metric("quarterly"),
    }
    for name, fake in fakes.items():
        monkeypatch.setattr(equicast.metrics, name, fake)
    return fakes


def test_stats_of_an_unknown_symbol_is_none(search: MarketSearch, vendor: FakeProvider) -> None:
    assert search.stats("NOPE") is None
    assert vendor.called("history") == []


def test_stats_copies_the_vendor_figures(
    search: MarketSearch, vendor: FakeProvider, metrics: dict[str, type[FakeMetric]]
) -> None:
    vendor.results["fundamentals"] = Fundamentals(
        currency="USD",
        price=100.0,
        market_cap=1e9,
        trailing_pe=25.0,
        forward_pe=20.0,
        peg_ratio=2.0,
        price_to_book=3.0,
        price_to_sales=4.0,
        ev_to_ebitda=12.0,
        forward_eps=5.0,
        free_cash_flow_per_share=7.0,
        gross_margin=0.4,
        operating_margin=0.3,
        profit_margin=0.2,
        return_on_equity=0.5,
        return_on_assets=0.1,
        debt_to_equity=1.5,
        beta=1.2,
        payout_ratio=0.3,
        day_low=98.0,
        day_high=102.0,
        year_low=80.0,
        year_high=120.0,
    )
    stats = search.stats(" AAPL ")
    assert stats is not None
    assert stats.currency == "USD"
    assert (stats.price, stats.market_cap, stats.beta) == (100.0, 1e9, 1.2)
    assert (stats.forward_pe, stats.peg_ratio) == (20.0, 2.0)
    assert (stats.price_to_book, stats.price_to_sales, stats.ev_to_ebitda) == (3.0, 4.0, 12.0)
    assert (stats.forward_eps, stats.free_cash_flow_per_share) == (5.0, 7.0)
    assert (stats.gross_margin, stats.operating_margin, stats.profit_margin) == (0.4, 0.3, 0.2)
    assert (stats.return_on_equity, stats.return_on_assets, stats.debt_to_equity) == (0.5, 0.1, 1.5)
    assert stats.payout_ratio == 0.3
    assert stats.day == PriceRange(98.0, 102.0)
    assert stats.year == PriceRange(80.0, 120.0)


def test_stats_calculates_the_risk_figures_from_the_history(
    search: MarketSearch, vendor: FakeProvider, metrics: dict[str, type[FakeMetric]]
) -> None:
    prices = [bar(DAY, 100.0)]
    vendor.results["fundamentals"] = Fundamentals(dividends_last_year=4)
    vendor.results["history"] = prices
    stats = search.stats("AAPL")
    assert stats is not None
    assert (stats.volatility, stats.sharpe_ratio, stats.max_drawdown) == (0.2, 1.1, -0.3)
    assert stats.dividend_frequency == "quarterly"
    assert metrics["AnnualizedVolatility"].seen == [prices]
    assert metrics["SharpeRatio"].seen == [prices]
    assert metrics["MaxDrawdown"].seen == [prices]
    assert metrics["DividendFrequency"].seen == [4]


def test_the_price_falls_back_to_the_last_close(
    search: MarketSearch, vendor: FakeProvider, metrics: dict[str, type[FakeMetric]]
) -> None:
    vendor.results["fundamentals"] = Fundamentals()
    vendor.results["history"] = [bar(DAY, 90.0), bar(DAY + timedelta(days=1), 95.0)]
    stats = search.stats("AAPL")
    assert stats is not None
    assert stats.price == 95.0


def test_without_price_or_history_the_price_is_none(
    search: MarketSearch, vendor: FakeProvider, metrics: dict[str, type[FakeMetric]]
) -> None:
    vendor.results["fundamentals"] = Fundamentals()
    stats = search.stats("AAPL")
    assert stats is not None
    assert stats.price is None


def test_the_day_range_falls_back_to_the_last_bar(
    search: MarketSearch, vendor: FakeProvider, metrics: dict[str, type[FakeMetric]]
) -> None:
    vendor.results["fundamentals"] = Fundamentals(price=100.0)
    vendor.results["history"] = [bar(DAY, 100.0, low=97.0, high=103.0)]
    stats = search.stats("AAPL")
    assert stats is not None
    assert stats.day == PriceRange(97.0, 103.0)


def test_the_year_range_falls_back_to_the_trailing_range(
    search: MarketSearch, vendor: FakeProvider, metrics: dict[str, type[FakeMetric]]
) -> None:
    vendor.results["fundamentals"] = Fundamentals(price=100.0)
    vendor.results["history"] = [bar(DAY, 100.0)]
    stats = search.stats("AAPL")
    assert stats is not None
    assert stats.year == PriceRange(90.0, 120.0)


def test_no_trailing_range_leaves_the_year_empty(
    search: MarketSearch,
    vendor: FakeProvider,
    monkeypatch: pytest.MonkeyPatch,
    metrics: dict[str, type[FakeMetric]],
) -> None:
    monkeypatch.setattr(equicast.metrics, "TrailingRange", metric(None))
    vendor.results["fundamentals"] = Fundamentals(price=100.0)
    vendor.results["history"] = [bar(DAY, 100.0)]
    stats = search.stats("AAPL")
    assert stats is not None
    assert stats.year is None


def test_vendor_ranges_are_kept_when_there_is_history(
    search: MarketSearch, vendor: FakeProvider, metrics: dict[str, type[FakeMetric]]
) -> None:
    vendor.results["fundamentals"] = Fundamentals(
        price=100.0, day_low=1.0, day_high=2.0, year_low=3.0, year_high=4.0
    )
    vendor.results["history"] = [bar(DAY, 100.0, low=97.0, high=103.0)]
    stats = search.stats("AAPL")
    assert stats is not None
    assert (stats.day, stats.year) == (PriceRange(1.0, 2.0), PriceRange(3.0, 4.0))
    assert metrics["TrailingRange"].seen == []


def test_an_inverted_vendor_range_is_replaced_from_the_history(
    search: MarketSearch, vendor: FakeProvider, metrics: dict[str, type[FakeMetric]]
) -> None:
    vendor.results["fundamentals"] = Fundamentals(price=100.0, day_low=5.0, day_high=1.0)
    vendor.results["history"] = [bar(DAY, 100.0, low=97.0, high=103.0)]
    stats = search.stats("AAPL")
    assert stats is not None
    assert stats.day == PriceRange(97.0, 103.0)


def test_without_history_or_vendor_ranges_the_ranges_are_none(
    search: MarketSearch, vendor: FakeProvider, metrics: dict[str, type[FakeMetric]]
) -> None:
    vendor.results["fundamentals"] = Fundamentals(price=100.0)
    stats = search.stats("AAPL")
    assert stats is not None
    assert (stats.day, stats.year) == (None, None)


def test_pe_is_the_price_over_trailing_eps(
    search: MarketSearch, vendor: FakeProvider, metrics: dict[str, type[FakeMetric]]
) -> None:
    vendor.results["fundamentals"] = Fundamentals(price=100.0, trailing_eps=4.0, trailing_pe=999.0)
    stats = search.stats("AAPL")
    assert stats is not None
    assert stats.pe_ratio == 25.0
    assert stats.trailing_eps == 4.0


@pytest.mark.parametrize("eps", [None, 0.0, -2.0])
def test_pe_falls_back_to_the_vendors_ratio(
    search: MarketSearch,
    vendor: FakeProvider,
    metrics: dict[str, type[FakeMetric]],
    eps: float | None,
) -> None:
    vendor.results["fundamentals"] = Fundamentals(price=100.0, trailing_eps=eps, trailing_pe=33.0)
    stats = search.stats("AAPL")
    assert stats is not None
    assert stats.pe_ratio == 33.0


def test_pe_is_the_vendors_without_a_price(
    search: MarketSearch, vendor: FakeProvider, metrics: dict[str, type[FakeMetric]]
) -> None:
    vendor.results["fundamentals"] = Fundamentals(trailing_eps=4.0, trailing_pe=33.0)
    stats = search.stats("AAPL")
    assert stats is not None
    assert stats.pe_ratio == 33.0


def test_dividend_yield_is_the_rate_over_the_price(
    search: MarketSearch, vendor: FakeProvider, metrics: dict[str, type[FakeMetric]]
) -> None:
    vendor.results["fundamentals"] = Fundamentals(price=200.0, dividend_rate=5.0)
    stats = search.stats("AAPL")
    assert stats is not None
    assert (stats.dividend_rate, stats.dividend_yield) == (5.0, 0.025)


@pytest.mark.parametrize(
    "facts",
    [
        Fundamentals(price=200.0),
        Fundamentals(price=200.0, dividend_rate=0.0),
        Fundamentals(dividend_rate=5.0),
        Fundamentals(price=0.0, dividend_rate=5.0),
    ],
)
def test_no_dividend_yield_without_a_rate_and_price(
    search: MarketSearch,
    vendor: FakeProvider,
    metrics: dict[str, type[FakeMetric]],
    facts: Fundamentals,
) -> None:
    vendor.results["fundamentals"] = facts
    stats = search.stats("AAPL")
    assert stats is not None
    assert stats.dividend_yield is None


def test_stats_is_an_instrument_stats(
    search: MarketSearch, vendor: FakeProvider, metrics: dict[str, type[FakeMetric]]
) -> None:
    vendor.results["fundamentals"] = Fundamentals(currency="USD")
    assert isinstance(search.stats("AAPL"), InstrumentStats)


@pytest.mark.parametrize("symbol", ["", "S" * 21])
def test_stats_refuses_a_bad_symbol(
    search: MarketSearch, vendor: FakeProvider, symbol: str
) -> None:
    with pytest.raises(ValidationError):
        search.stats(symbol)
    assert vendor.calls == []


def test_stats_passes_vendor_failures_through(search: MarketSearch, vendor: FakeProvider) -> None:
    vendor.results["fundamentals"] = MarketDataError("offline")
    with pytest.raises(MarketDataError):
        search.stats("AAPL")
