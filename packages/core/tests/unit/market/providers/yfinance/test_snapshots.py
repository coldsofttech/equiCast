from typing import Any

import pytest

from equicast.market import Snapshot
from equicast.market._settings import _QUOTE_FIELDS, _QUOTE_PATH
from equicast.market.providers.yfinance.snapshots import _number, snapshot_from_quote


def test_path_and_fields() -> None:
    assert _QUOTE_PATH == "/v7/finance/quote"
    assert _QUOTE_FIELDS.split(",") == [
        "symbol",
        "longName",
        "shortName",
        "exchange",
        "currency",
        "regularMarketPrice",
        "regularMarketChangePercent",
        "marketCap",
        "netAssets",
        "trailingPE",
        "dividendYield",
        "averageDailyVolume3Month",
        "volume24Hr",
        "circulatingSupply",
        "expireDate",
        "openInterest",
        "sector",
        "industry",
        "quoteType",
    ]


@pytest.mark.parametrize(("value", "expected"), [(1, 1.0), (0, 0.0), (-2.5, -2.5), (1e20, 1e20)])
def test_number_returns_a_float(value: Any, expected: float) -> None:
    assert _number(value) == expected
    assert type(_number(value)) is float


@pytest.mark.parametrize("value", [None, True, False, "1", float("nan"), [1], {"a": 1}])
def test_number_refuses_other_values(value: Any) -> None:
    assert _number(value) is None


def test_every_field_is_mapped() -> None:
    quote = {
        "symbol": "AAPL",
        "longName": "Apple Inc.",
        "shortName": "Apple",
        "exchange": "NMS",
        "currency": "USD",
        "regularMarketPrice": 200.0,
        "regularMarketChangePercent": 1.25,
        "marketCap": 3e12,
        "trailingPE": 33.0,
        "dividendYield": 0.5,
        "averageDailyVolume3Month": 5e7,
        "sector": "Technology",
        "industry": "Consumer Electronics",
    }
    assert snapshot_from_quote(quote) == Snapshot(
        "AAPL",
        "Apple Inc.",
        "NMS",
        "USD",
        200.0,
        1.25,
        3e12,
        33.0,
        0.5,
        5e7,
        sector="Technology",
        industry="Consumer Electronics",
    )


def test_only_a_symbol_gives_empty_figures() -> None:
    assert snapshot_from_quote({"symbol": "X"}) == Snapshot("X")


def test_the_short_name_is_the_fallback() -> None:
    assert snapshot_from_quote({"symbol": "X", "shortName": "Short"}).name == "Short"
    assert snapshot_from_quote({"symbol": "X", "longName": "Long", "shortName": "S"}).name == "Long"


def test_net_assets_stand_in_for_a_fund_market_cap() -> None:
    assert snapshot_from_quote({"symbol": "F", "netAssets": 5e9}).market_cap == 5e9


def test_market_cap_wins_over_net_assets() -> None:
    assert (
        snapshot_from_quote({"symbol": "F", "marketCap": 1e9, "netAssets": 5e9}).market_cap == 1e9
    )


def test_a_zero_market_cap_falls_back_to_net_assets() -> None:
    assert snapshot_from_quote({"symbol": "F", "marketCap": 0, "netAssets": 5e9}).market_cap == 5e9


def test_no_market_cap_or_net_assets_gives_none() -> None:
    assert snapshot_from_quote({"symbol": "F"}).market_cap is None


def test_unusable_numbers_are_none() -> None:
    quote = {"symbol": "X", "regularMarketPrice": "n/a", "trailingPE": float("nan")}
    snapshot = snapshot_from_quote(quote)
    assert snapshot.price is None
    assert snapshot.pe_ratio is None


def test_a_numeric_symbol_is_text() -> None:
    assert snapshot_from_quote({"symbol": 123}).symbol == "123"


def test_missing_symbol_raises() -> None:
    with pytest.raises(KeyError):
        snapshot_from_quote({})
