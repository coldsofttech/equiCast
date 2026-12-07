"""The Yahoo provider hands each call to its loader."""

from collections.abc import Callable
from typing import Any

import pytest

from equicast_market import MarketDataError
from equicast_market.config._settings import _MIN_INTERVAL_SECONDS
from equicast_market.providers.yfinance._provider import _YahooProvider

from .clock import Clock

pytestmark = pytest.mark.usefixtures("clock")


THROTTLED: list[tuple[str, str, tuple[Any, ...], tuple[Any, ...]]] = [
    ("search", "_search_instruments", ("apple", 5), ("apple", 5)),
    ("snapshots", "_load_snapshots", (["A"],), (["A"],)),
    ("details", "_load_details", ("A",), ("A",)),
    ("profile", "_load_profile", ("A",), ("A",)),
    ("fundamentals", "_load_fundamentals", ("A",), ("A",)),
    ("history", "_load_history", ("A",), ("A",)),
    ("dividends", "_load_dividends", ("A",), ("A",)),
    ("intraday", "_load_intraday", ("A", "5m"), ("A", "5m")),
    ("news", "_load_news", ("A",), ("A",)),
    ("events", "_load_events", ("A",), ("A",)),
    ("quote", "_load_quote", ("A",), ("A",)),
    ("market_open", "_load_market_open", ("A",), ("A",)),
]


UNTHROTTLED: list[tuple[str, str, tuple[Any, ...]]] = [
    ("website", "_load_website", ("A",)),
    ("recent_history", "_load_recent_history", ("A", 1)),
    ("icon", "_fetch_favicon", ("a.com",)),
]


LOADER_MODULES = {
    "_search_instruments": "equicast_market.providers.yfinance._search",
    "_load_snapshots": "equicast_market.providers.yfinance.snapshots",
    "_load_details": "equicast_market.providers.yfinance._details",
    "_load_profile": "equicast_market.providers.yfinance._profile",
    "_load_fundamentals": "equicast_market.providers.yfinance._fundamentals",
    "_load_history": "equicast_market.providers.yfinance._history",
    "_load_dividends": "equicast_market.providers.yfinance._dividends",
    "_load_intraday": "equicast_market.providers.yfinance._intraday",
    "_load_news": "equicast_market.providers.yfinance._news",
    "_load_events": "equicast_market.providers.yfinance._events",
    "_load_quote": "equicast_market.providers.yfinance._quote",
    "_load_market_open": "equicast_market.providers.yfinance._market_state",
    "_load_website": "equicast_market.providers.yfinance._bulk",
    "_load_recent_history": "equicast_market.providers.yfinance._bulk",
    "_fetch_favicon": "equicast_market._icons",
}


def _patch_loader(monkeypatch: pytest.MonkeyPatch, name: str, fake: Callable[..., Any]) -> None:
    """Replace a loader where it is defined, since the provider imports it when a method runs."""
    monkeypatch.setattr(f"{LOADER_MODULES[name]}.{name}", fake)


def _stub(monkeypatch: pytest.MonkeyPatch, name: str, result: Any) -> list[tuple[Any, ...]]:
    calls: list[tuple[Any, ...]] = []

    def fake(*args: Any) -> Any:
        calls.append(args)
        if isinstance(result, Exception):
            raise result
        return result

    _patch_loader(monkeypatch, name, fake)
    return calls


@pytest.mark.parametrize(("method", "loader", "args", "forwarded"), THROTTLED)
def test_throttled_methods_call_their_loader(
    monkeypatch: pytest.MonkeyPatch,
    method: str,
    loader: str,
    args: tuple[Any, ...],
    forwarded: tuple[Any, ...],
) -> None:
    calls = _stub(monkeypatch, loader, "result")
    assert getattr(_YahooProvider(), method)(*args) == "result"
    assert calls == [forwarded]


@pytest.mark.parametrize(("method", "loader", "args", "forwarded"), THROTTLED)
def test_throttled_methods_retry_failures(
    monkeypatch: pytest.MonkeyPatch,
    method: str,
    loader: str,
    args: tuple[Any, ...],
    forwarded: tuple[Any, ...],
) -> None:
    attempts = {"n": 0}

    def flaky(*a: Any) -> str:
        attempts["n"] += 1
        if attempts["n"] == 1:
            raise MarketDataError("x")
        return "ok"

    _patch_loader(monkeypatch, loader, flaky)
    assert getattr(_YahooProvider(), method)(*args) == "ok"
    assert attempts["n"] == 2


@pytest.mark.parametrize(("method", "loader", "args"), UNTHROTTLED)
def test_bulk_methods_call_their_loader(
    monkeypatch: pytest.MonkeyPatch, method: str, loader: str, args: tuple[Any, ...]
) -> None:
    calls = _stub(monkeypatch, loader, "result")
    assert getattr(_YahooProvider(), method)(*args) == "result"
    assert calls == [args]


@pytest.mark.parametrize(("method", "loader", "args"), UNTHROTTLED)
def test_bulk_methods_are_neither_throttled_nor_retried(
    monkeypatch: pytest.MonkeyPatch, clock: Clock, method: str, loader: str, args: tuple[Any, ...]
) -> None:
    calls = _stub(monkeypatch, loader, MarketDataError("x"))
    provider = _YahooProvider()
    with pytest.raises(MarketDataError):
        getattr(provider, method)(*args)
    with pytest.raises(MarketDataError):
        getattr(provider, method)(*args)
    assert len(calls) == 2
    assert clock.sleeps == []


def test_default_arguments_are_forwarded(monkeypatch: pytest.MonkeyPatch) -> None:
    search = _stub(monkeypatch, "_search_instruments", [])
    intraday = _stub(monkeypatch, "_load_intraday", None)
    provider = _YahooProvider()
    provider.search("apple")
    provider.intraday("AAPL")
    assert search == [("apple", 10)]
    assert intraday == [("AAPL", "1h")]


def test_throttled_calls_are_spaced_out(monkeypatch: pytest.MonkeyPatch, clock: Clock) -> None:
    _stub(monkeypatch, "_load_quote", None)
    provider = _YahooProvider()
    provider.quote("A")
    provider.quote("B")
    assert clock.sleeps == [pytest.approx(_MIN_INTERVAL_SECONDS)]


def test_every_public_method_is_documented() -> None:
    methods: list[Callable[..., Any]] = [
        getattr(_YahooProvider, name) for name in dir(_YahooProvider) if not name.startswith("_")
    ]
    assert len(methods) == 16
    assert all(method.__doc__ for method in methods)


def test_the_provider_has_the_interface_of_the_protocol() -> None:
    import inspect

    from equicast_market import MarketDataProvider

    wanted = {
        n for n, _ in inspect.getmembers(MarketDataProvider, inspect.isfunction) if n[0] != "_"
    }
    found = {n for n, _ in inspect.getmembers(_YahooProvider, inspect.isfunction) if n[0] != "_"}
    assert found == wanted
    for name in wanted:
        assert list(inspect.signature(getattr(_YahooProvider, name)).parameters) == list(
            inspect.signature(getattr(MarketDataProvider, name)).parameters
        )
