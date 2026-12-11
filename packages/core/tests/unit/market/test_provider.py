import inspect
import typing
from typing import Any

import pytest

import equicast.market
from equicast.market import MarketDataProvider
from equicast.market import _provider as provider_module
from equicast.market._cache import CachedProvider
from equicast.market._models import (
    CompanyProfile,
    Dividend,
    Fundamentals,
    FundFacts,
    FundHoldings,
    Instrument,
    InstrumentDetails,
    IntradaySeries,
    NewsArticle,
    PriceBar,
    Quote,
    Snapshot,
)

# The protocol's annotations are strings, so they are resolved against the package's names.
NAMES = {name: getattr(equicast.market, name) for name in equicast.market.__all__}
METHODS = {
    "details",
    "search",
    "snapshots",
    "website",
    "fund_facts",
    "fund_holdings",
    "recent_history",
    "profile",
    "fundamentals",
    "history",
    "dividends",
    "ex_dividend",
    "intraday",
    "news",
    "events",
    "quote",
    "market_open",
    "icon",
}


def _public_methods(cls: type) -> set[str]:
    return {name for name, member in inspect.getmembers(cls, inspect.isfunction) if name[0] != "_"}


def test_protocol_is_exported_from_the_package() -> None:
    assert MarketDataProvider is provider_module.MarketDataProvider


def test_class_is_a_protocol() -> None:
    assert getattr(MarketDataProvider, "_is_protocol", False)


def test_protocol_declares_exactly_the_expected_methods() -> None:
    assert _public_methods(MarketDataProvider) == METHODS


@pytest.mark.parametrize("name", sorted(METHODS))
def test_every_method_is_documented_and_lists_its_errors(name: str) -> None:
    doc = inspect.getdoc(getattr(MarketDataProvider, name))
    assert doc
    assert "MarketDataError" in doc


@pytest.mark.parametrize(
    ("name", "parameters"),
    [
        ("details", ["self", "symbol"]),
        ("search", ["self", "query", "limit"]),
        ("snapshots", ["self", "symbols"]),
        ("website", ["self", "symbol"]),
        ("fund_facts", ["self", "symbol"]),
        ("fund_holdings", ["self", "symbol"]),
        ("recent_history", ["self", "symbol", "years"]),
        ("profile", ["self", "symbol"]),
        ("fundamentals", ["self", "symbol"]),
        ("history", ["self", "symbol"]),
        ("dividends", ["self", "symbol"]),
        ("intraday", ["self", "symbol", "interval"]),
        ("news", ["self", "symbol"]),
        ("events", ["self", "symbol"]),
        ("quote", ["self", "symbol"]),
        ("market_open", ["self", "symbol"]),
        ("icon", ["self", "website"]),
    ],
)
def test_method_parameters(name: str, parameters: list[str]) -> None:
    signature = inspect.signature(getattr(MarketDataProvider, name))
    assert list(signature.parameters) == parameters


def test_defaults() -> None:
    search = inspect.signature(MarketDataProvider.search)
    intraday = inspect.signature(MarketDataProvider.intraday)
    assert search.parameters["limit"].default == 10
    assert intraday.parameters["interval"].default == "1h"


@pytest.mark.parametrize(
    ("name", "returns"),
    [
        ("details", InstrumentDetails | None),
        ("search", list[Instrument]),
        ("snapshots", list[Snapshot]),
        ("website", str),
        ("fund_facts", FundFacts),
        ("fund_holdings", FundHoldings | None),
        ("recent_history", list[PriceBar]),
        ("profile", CompanyProfile | None),
        ("fundamentals", Fundamentals | None),
        ("history", list[PriceBar]),
        ("dividends", list[Dividend]),
        ("intraday", IntradaySeries),
        ("news", list[NewsArticle]),
        ("quote", Quote | None),
        ("market_open", bool | None),
        ("icon", bytes | None),
    ],
)
def test_method_return_types(name: str, returns: Any) -> None:
    hints = typing.get_type_hints(getattr(MarketDataProvider, name), localns=NAMES)
    assert hints["return"] == returns


def test_events_return_type_is_a_list_of_market_events() -> None:
    from equicast.market import MarketEvent

    hints = typing.get_type_hints(MarketDataProvider.events, localns=NAMES)
    assert hints["return"] == list[MarketEvent]


class Minimal(MarketDataProvider):
    """Subclassing the protocol explicitly gives the bodies a chance to run."""


@pytest.mark.parametrize(
    ("name", "args"),
    [
        ("details", ("A",)),
        ("search", ("a",)),
        ("snapshots", (["A"],)),
        ("website", ("A",)),
        ("fund_facts", ("A",)),
        ("fund_holdings", ("A",)),
        ("recent_history", ("A",)),
        ("profile", ("A",)),
        ("fundamentals", ("A",)),
        ("history", ("A",)),
        ("dividends", ("A",)),
        ("ex_dividend", ("A",)),
        ("intraday", ("A",)),
        ("news", ("A",)),
        ("events", ("A",)),
        ("quote", ("A",)),
        ("market_open", ("A",)),
        ("icon", ("a.com",)),
    ],
)
def test_protocol_bodies_do_nothing(name: str, args: tuple[Any, ...]) -> None:
    assert getattr(Minimal(), name)(*args) is None  # type: ignore[abstract]


def test_protocol_is_not_runtime_checkable() -> None:
    with pytest.raises(TypeError):
        isinstance(object(), MarketDataProvider)  # type: ignore[misc]


def test_the_cached_provider_has_the_same_interface() -> None:
    assert _public_methods(CachedProvider) - {"clear"} == METHODS


@pytest.mark.parametrize("name", sorted(METHODS))
def test_the_cached_provider_has_the_same_parameters(name: str) -> None:
    wanted = inspect.signature(getattr(MarketDataProvider, name))
    found = inspect.signature(getattr(CachedProvider, name))
    assert list(found.parameters) == list(wanted.parameters)
    assert [p.default for p in found.parameters.values()] == [
        p.default for p in wanted.parameters.values()
    ]


def test_a_plain_class_can_satisfy_the_protocol() -> None:
    class Stub:
        def details(self, symbol: str) -> InstrumentDetails | None:
            return InstrumentDetails(symbol)

        def quote(self, symbol: str) -> Quote | None:
            return Quote(1.0)

    stub = Stub()
    assert stub.details("A") == InstrumentDetails("A")
    assert stub.quote("A") == Quote(1.0)
