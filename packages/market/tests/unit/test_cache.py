import dataclasses
from collections.abc import Callable, Iterator
from datetime import date, datetime
from pathlib import Path
from typing import Any

import pytest

from equicast_market import MarketDataError
from equicast_market.cache import CACHE_VERSION, CachedProvider
from equicast_market.config import CacheTtls
from equicast_market.models import (
    CompanyProfile,
    Dividend,
    EarningsEvent,
    Fundamentals,
    FundFacts,
    Instrument,
    InstrumentDetails,
    IntradaySeries,
    NewsArticle,
    PriceBar,
    Quote,
    Snapshot,
)

pytest.importorskip("diskcache")


class FakeProvider:
    """A stand-in vendor that counts calls and returns whatever was set in ``results``."""

    def __init__(self) -> None:
        self.calls: list[tuple[str, tuple[Any, ...]]] = []
        self.results: dict[str, Any] = {}
        self.error: Exception | None = None

    def _call(self, name: str, *args: Any) -> Any:
        self.calls.append((name, args))
        if self.error is not None:
            raise self.error
        return self.results.get(name)

    def count(self, name: str) -> int:
        return sum(1 for called, _ in self.calls if called == name)

    def search(self, query: str, limit: int = 10) -> list[Instrument]:
        return self._call("search", query, limit) or []

    def snapshots(self, symbols: list[str]) -> list[Snapshot]:
        return self._call("snapshots", symbols) or []

    def website(self, symbol: str) -> str:
        return self._call("website", symbol) or ""

    def recent_history(self, symbol: str, years: int = 1) -> list[PriceBar]:
        return self._call("recent_history", symbol, years) or []

    def fund_facts(self, symbol: str) -> FundFacts:
        return self._call("fund_facts", symbol) or FundFacts()

    def details(self, symbol: str) -> InstrumentDetails | None:
        return self._call("details", symbol)  # type: ignore[no-any-return]

    def profile(self, symbol: str) -> CompanyProfile | None:
        return self._call("profile", symbol)  # type: ignore[no-any-return]

    def fundamentals(self, symbol: str) -> Fundamentals | None:
        return self._call("fundamentals", symbol)  # type: ignore[no-any-return]

    def history(self, symbol: str) -> list[PriceBar]:
        return self._call("history", symbol) or []

    def news(self, symbol: str) -> list[NewsArticle]:
        return self._call("news", symbol) or []

    def events(self, symbol: str) -> list[Any]:
        return self._call("events", symbol) or []

    def dividends(self, symbol: str) -> list[Dividend]:
        return self._call("dividends", symbol) or []

    def intraday(self, symbol: str, interval: str = "1h") -> IntradaySeries:
        return self._call("intraday", symbol, interval) or IntradaySeries()

    def quote(self, symbol: str) -> Quote | None:
        return self._call("quote", symbol)  # type: ignore[no-any-return]

    def market_open(self, symbol: str) -> bool | None:
        return self._call("market_open", symbol)  # type: ignore[no-any-return]

    def icon(self, website: str) -> bytes | None:
        return self._call("icon", website)  # type: ignore[no-any-return]


@pytest.fixture
def vendor() -> FakeProvider:
    return FakeProvider()


@pytest.fixture
def cached(vendor: FakeProvider, tmp_path: Path) -> Iterator[CachedProvider]:
    provider = CachedProvider(vendor, tmp_path / "cache")
    yield provider
    provider._cache.close()


DAY = date(2026, 3, 1)
BAR = PriceBar(DAY, 1.0, 2.0, 0.5, 1.5, 100.0)
ARTICLE = NewsArticle("T", "P", "https://x.example", datetime(2026, 3, 1, 12))
DIVIDEND = Dividend(DAY, 0.5)
EVENT = EarningsEvent(DAY, 1.0)
INSTRUMENT = Instrument("AAPL", "Apple Inc.")

# (method, shipped value, whether the vendor answer is a list, whether an empty answer is kept)
CACHED_OBJECTS: list[tuple[str, Any]] = [
    ("details", InstrumentDetails("AAPL", "Apple Inc.")),
    ("profile", CompanyProfile(sector="Tech")),
    ("fundamentals", Fundamentals(price=1.0)),
    ("icon", b"\x89PNG"),
    ("market_open", True),
]
CACHED_LISTS: list[tuple[str, Any]] = [
    ("history", BAR),
    ("news", ARTICLE),
    ("events", EVENT),
    ("dividends", DIVIDEND),
]
UNCACHED: list[tuple[str, tuple[Any, ...], Any]] = [
    ("snapshots", (["AAPL"],), [Snapshot("AAPL")]),
    ("website", ("AAPL",), "https://apple.com"),
    ("recent_history", ("AAPL", 1), [BAR]),
    ("intraday", ("AAPL", "1h"), IntradaySeries()),
    ("quote", ("AAPL",), Quote(1.0)),
]


def test_cache_version_is_positive_int() -> None:
    assert isinstance(CACHE_VERSION, int)
    assert CACHE_VERSION > 0


def test_ttls_defaults() -> None:
    ttls = CacheTtls()
    day = 24 * 60 * 60
    for field in ("search", "details", "profile", "fundamentals", "history", "events"):
        assert getattr(ttls, field) == day
    assert ttls.dividends == day
    assert ttls.icon == day
    assert ttls.news == 15 * 60
    assert ttls.market_open == 60


def test_ttls_are_frozen_and_overridable() -> None:
    assert CacheTtls(news=5).news == 5
    with pytest.raises(dataclasses.FrozenInstanceError):
        CacheTtls().news = 1  # type: ignore[misc]


# --- search -------------------------------------------------------------------------------------


def test_search_hits_vendor_once_then_cache(cached: CachedProvider, vendor: FakeProvider) -> None:
    vendor.results["search"] = [INSTRUMENT]
    assert cached.search("apple") == [INSTRUMENT]
    assert cached.search("apple") == [INSTRUMENT]
    assert vendor.count("search") == 1


def test_search_returns_a_fresh_list_each_time(
    cached: CachedProvider, vendor: FakeProvider
) -> None:
    vendor.results["search"] = [INSTRUMENT]
    cached.search("apple")
    first = cached.search("apple")
    first.append(Instrument("X"))
    assert cached.search("apple") == [INSTRUMENT]


def test_search_key_ignores_case_and_surrounding_space(
    cached: CachedProvider, vendor: FakeProvider
) -> None:
    vendor.results["search"] = [INSTRUMENT]
    cached.search("Apple")
    cached.search("  APPLE ")
    assert vendor.count("search") == 1


def test_search_key_includes_the_limit(cached: CachedProvider, vendor: FakeProvider) -> None:
    vendor.results["search"] = [INSTRUMENT]
    cached.search("apple", 5)
    cached.search("apple", 10)
    assert vendor.count("search") == 2


def test_search_passes_arguments_to_vendor(cached: CachedProvider, vendor: FakeProvider) -> None:
    cached.search("  Apple ", 3)
    assert vendor.calls == [("search", ("  Apple ", 3))]


def test_search_default_limit_is_ten(cached: CachedProvider, vendor: FakeProvider) -> None:
    cached.search("apple")
    assert vendor.calls == [("search", ("apple", 10))]


def test_search_caches_an_empty_result(cached: CachedProvider, vendor: FakeProvider) -> None:
    assert cached.search("nothing") == []
    assert cached.search("nothing") == []
    assert vendor.count("search") == 1


def test_failed_search_is_not_cached(cached: CachedProvider, vendor: FakeProvider) -> None:
    vendor.error = MarketDataError("down")
    with pytest.raises(MarketDataError):
        cached.search("apple")
    vendor.error = None
    vendor.results["search"] = [INSTRUMENT]
    assert cached.search("apple") == [INSTRUMENT]
    assert vendor.count("search") == 2


# --- single objects, market state and icons -------------------------------------------------------


@pytest.mark.parametrize(("method", "value"), CACHED_OBJECTS)
def test_object_is_fetched_once_then_cached(
    cached: CachedProvider, vendor: FakeProvider, method: str, value: Any
) -> None:
    vendor.results[method] = value
    call: Callable[[str], Any] = getattr(cached, method)
    assert call("AAPL") == value
    assert call("AAPL") == value
    assert vendor.count(method) == 1


@pytest.mark.parametrize(("method", "value"), CACHED_OBJECTS)
def test_object_key_ignores_case_and_space(
    cached: CachedProvider, vendor: FakeProvider, method: str, value: Any
) -> None:
    vendor.results[method] = value
    call: Callable[[str], Any] = getattr(cached, method)
    call("Aapl")
    call(" AAPL ")
    assert vendor.count(method) == 1


@pytest.mark.parametrize(("method", "value"), CACHED_OBJECTS)
def test_object_keys_differ_per_symbol(
    cached: CachedProvider, vendor: FakeProvider, method: str, value: Any
) -> None:
    vendor.results[method] = value
    call: Callable[[str], Any] = getattr(cached, method)
    call("AAPL")
    call("MSFT")
    assert vendor.count(method) == 2


@pytest.mark.parametrize(("method", "value"), CACHED_OBJECTS)
def test_missing_object_is_not_cached(
    cached: CachedProvider, vendor: FakeProvider, method: str, value: Any
) -> None:
    call: Callable[[str], Any] = getattr(cached, method)
    assert call("AAPL") is None
    assert call("AAPL") is None
    assert vendor.count(method) == 2
    vendor.results[method] = value
    assert call("AAPL") == value


@pytest.mark.parametrize(("method", "value"), CACHED_OBJECTS)
def test_object_errors_propagate_and_are_not_cached(
    cached: CachedProvider, vendor: FakeProvider, method: str, value: Any
) -> None:
    call: Callable[[str], Any] = getattr(cached, method)
    vendor.error = MarketDataError("down")
    with pytest.raises(MarketDataError):
        call("AAPL")
    vendor.error = None
    vendor.results[method] = value
    assert call("AAPL") == value


def test_market_open_false_is_cached(cached: CachedProvider, vendor: FakeProvider) -> None:
    vendor.results["market_open"] = False
    assert cached.market_open("AAPL") is False
    assert cached.market_open("AAPL") is False
    assert vendor.count("market_open") == 1


def test_market_open_returns_a_bool(cached: CachedProvider, vendor: FakeProvider) -> None:
    vendor.results["market_open"] = True
    cached.market_open("AAPL")
    assert cached.market_open("AAPL") is True


def test_icon_returns_bytes_when_cached(cached: CachedProvider, vendor: FakeProvider) -> None:
    vendor.results["icon"] = b"icon-bytes"
    cached.icon("https://apple.com")
    result = cached.icon("https://apple.com")
    assert result == b"icon-bytes"
    assert isinstance(result, bytes)


def test_icon_key_ignores_case_and_space(cached: CachedProvider, vendor: FakeProvider) -> None:
    vendor.results["icon"] = b"x"
    cached.icon("https://Apple.com")
    cached.icon("  https://apple.com ")
    assert vendor.count("icon") == 1


def test_details_cached_value_is_equal_to_original(
    cached: CachedProvider, vendor: FakeProvider
) -> None:
    details = InstrumentDetails("AAPL", "Apple Inc.", isin="US0378331005")
    vendor.results["details"] = details
    assert cached.details("AAPL") == details
    assert cached.details("AAPL") == details


# --- list results ---------------------------------------------------------------------------------


@pytest.mark.parametrize(("method", "item"), CACHED_LISTS)
def test_list_is_fetched_once_then_cached(
    cached: CachedProvider, vendor: FakeProvider, method: str, item: Any
) -> None:
    vendor.results[method] = [item]
    call: Callable[[str], Any] = getattr(cached, method)
    assert call("AAPL") == [item]
    assert call("AAPL") == [item]
    assert vendor.count(method) == 1


@pytest.mark.parametrize(("method", "item"), CACHED_LISTS)
def test_cached_list_is_a_fresh_list(
    cached: CachedProvider, vendor: FakeProvider, method: str, item: Any
) -> None:
    vendor.results[method] = [item]
    call: Callable[[str], Any] = getattr(cached, method)
    call("AAPL")
    first = call("AAPL")
    assert isinstance(first, list)
    first.clear()
    assert call("AAPL") == [item]


@pytest.mark.parametrize(("method", "item"), CACHED_LISTS)
def test_empty_list_is_not_cached(
    cached: CachedProvider, vendor: FakeProvider, method: str, item: Any
) -> None:
    call: Callable[[str], Any] = getattr(cached, method)
    assert call("AAPL") == []
    assert call("AAPL") == []
    assert vendor.count(method) == 2
    vendor.results[method] = [item]
    assert call("AAPL") == [item]


@pytest.mark.parametrize(("method", "item"), CACHED_LISTS)
def test_list_key_ignores_case_and_space(
    cached: CachedProvider, vendor: FakeProvider, method: str, item: Any
) -> None:
    vendor.results[method] = [item]
    call: Callable[[str], Any] = getattr(cached, method)
    call("Aapl")
    call(" AAPL ")
    assert vendor.count(method) == 1


@pytest.mark.parametrize(("method", "item"), CACHED_LISTS)
def test_list_errors_propagate(
    cached: CachedProvider, vendor: FakeProvider, method: str, item: Any
) -> None:
    vendor.error = MarketDataError("down")
    call: Callable[[str], Any] = getattr(cached, method)
    with pytest.raises(MarketDataError):
        call("AAPL")


def test_different_kinds_do_not_share_keys(cached: CachedProvider, vendor: FakeProvider) -> None:
    vendor.results["history"] = [BAR]
    vendor.results["news"] = [ARTICLE]
    cached.history("AAPL")
    assert cached.news("AAPL") == [ARTICLE]


# --- never cached -----------------------------------------------------------------------------


@pytest.mark.parametrize(("method", "args", "value"), UNCACHED)
def test_uncached_calls_always_reach_the_vendor(
    cached: CachedProvider,
    vendor: FakeProvider,
    method: str,
    args: tuple[Any, ...],
    value: Any,
) -> None:
    vendor.results[method] = value
    call: Callable[..., Any] = getattr(cached, method)
    assert call(*args) == value
    assert call(*args) == value
    assert vendor.count(method) == 2


@pytest.mark.parametrize(("method", "args", "value"), UNCACHED)
def test_uncached_calls_pass_errors_through(
    cached: CachedProvider,
    vendor: FakeProvider,
    method: str,
    args: tuple[Any, ...],
    value: Any,
) -> None:
    vendor.error = MarketDataError("down")
    call: Callable[..., Any] = getattr(cached, method)
    with pytest.raises(MarketDataError):
        call(*args)


def test_intraday_passes_the_interval(cached: CachedProvider, vendor: FakeProvider) -> None:
    cached.intraday("AAPL", "5m")
    cached.intraday("AAPL")
    assert vendor.calls == [("intraday", ("AAPL", "5m")), ("intraday", ("AAPL", "1h"))]


# --- expiry, clear, persistence -------------------------------------------------------------------


def test_entries_use_their_ttl(
    vendor: FakeProvider, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    ttls = CacheTtls(search=1, details=2, news=3, market_open=4, icon=5, history=6)
    provider = CachedProvider(vendor, tmp_path / "c", ttls)
    seen: dict[str, float] = {}
    original = provider._cache.set

    def spy(key: Any, value: Any, expire: float | None = None, **kwargs: Any) -> Any:
        seen[key[1]] = expire  # type: ignore[assignment]
        return original(key, value, expire=expire, **kwargs)

    monkeypatch.setattr(provider._cache, "set", spy)
    vendor.results.update(
        search=[INSTRUMENT],
        details=InstrumentDetails("A"),
        news=[ARTICLE],
        market_open=True,
        icon=b"x",
        history=[BAR],
    )
    provider.search("a")
    provider.details("A")
    provider.news("A")
    provider.market_open("A")
    provider.icon("a.com")
    provider.history("A")
    assert seen == {
        "search": 1,
        "details": 2,
        "news": 3,
        "market_open": 4,
        "icon": 5,
        "history": 6,
    }
    provider._cache.close()


def test_expired_entry_is_fetched_again(
    vendor: FakeProvider, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    import time

    provider = CachedProvider(vendor, tmp_path / "c", CacheTtls(search=10))
    vendor.results["search"] = [INSTRUMENT]
    provider.search("a")
    now = time.time()
    monkeypatch.setattr(time, "time", lambda: now + 11)
    provider.search("a")
    assert vendor.count("search") == 2
    provider._cache.close()


def test_no_connection_is_left_open_between_calls(
    cached: CachedProvider, vendor: FakeProvider
) -> None:
    import shutil

    vendor.results.update(search=[INSTRUMENT])
    cached.search("a")
    # Windows refuses to delete a folder holding an open database.
    shutil.rmtree(cached._cache.directory)


def test_clear_forgets_everything(cached: CachedProvider, vendor: FakeProvider) -> None:
    vendor.results.update(search=[INSTRUMENT], details=InstrumentDetails("A"), icon=b"x")
    cached.search("a")
    cached.details("A")
    cached.icon("a.com")
    cached.clear()
    cached.search("a")
    cached.details("A")
    cached.icon("a.com")
    assert vendor.count("search") == 2
    assert vendor.count("details") == 2
    assert vendor.count("icon") == 2


def test_cache_survives_a_restart(vendor: FakeProvider, tmp_path: Path) -> None:
    vendor.results["search"] = [INSTRUMENT]
    first = CachedProvider(vendor, tmp_path / "c")
    first.search("apple")
    first._cache.close()
    second = CachedProvider(vendor, tmp_path / "c")
    assert second.search("apple") == [INSTRUMENT]
    assert vendor.count("search") == 1
    second._cache.close()


def test_a_different_cache_version_is_not_reused(
    vendor: FakeProvider, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    import equicast_market.cache as cache_module

    vendor.results["search"] = [INSTRUMENT]
    first = CachedProvider(vendor, tmp_path / "c")
    first.search("apple")
    first._cache.close()
    monkeypatch.setattr(cache_module, "CACHE_VERSION", CACHE_VERSION + 1)
    second = CachedProvider(vendor, tmp_path / "c")
    second.search("apple")
    assert vendor.count("search") == 2
    second._cache.close()


def test_directory_is_created(vendor: FakeProvider, tmp_path: Path) -> None:
    target = tmp_path / "nested" / "cache"
    provider = CachedProvider(vendor, target)
    assert target.is_dir()
    provider._cache.close()
