"""Searches, single objects, market state and icons."""

from collections.abc import Callable
from typing import Any

import pytest

from equicast.errors import MarketDataError
from equicast.market._cache import CachedProvider
from equicast.market._models import Instrument, InstrumentDetails

from .fakes import CACHED_OBJECTS, INSTRUMENT, FakeProvider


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


_TABLE_KEPT = {"details", "profile"}  # kept in the info tables, where a missing answer is not


@pytest.mark.parametrize(
    ("method", "value"), [o for o in CACHED_OBJECTS if o[0] not in _TABLE_KEPT]
)
def test_missing_object_is_remembered_so_the_vendor_is_not_asked_again(
    cached: CachedProvider, vendor: FakeProvider, method: str, value: Any
) -> None:
    call: Callable[[str], Any] = getattr(cached, method)
    assert call("AAPL") is None
    assert call("AAPL") is None
    assert vendor.count(method) == 1


@pytest.mark.parametrize(("method", "value"), [o for o in CACHED_OBJECTS if o[0] in _TABLE_KEPT])
def test_missing_info_is_not_kept(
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
