"""List answers, and the calls that are never cached."""

from collections.abc import Callable
from typing import Any

import pytest

from equicast.errors import MarketDataError
from equicast.market._cache import CachedProvider

from .fakes import ARTICLE, BAR, CACHED_LISTS, UNCACHED, FakeProvider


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


def test_a_history_that_ended_long_ago_is_never_kept(
    cached: CachedProvider, vendor: FakeProvider
) -> None:
    from dataclasses import replace
    from datetime import date, timedelta

    old = replace(BAR, day=date.today() - timedelta(days=130))
    vendor.results["history"] = [old]
    assert cached.history("EA") == [old]
    assert cached.history("EA") == [old]
    assert vendor.count("history") == 2
