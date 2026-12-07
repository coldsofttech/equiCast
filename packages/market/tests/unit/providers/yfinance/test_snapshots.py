import logging
from typing import Any

import pytest

from equicast_market import MarketDataError, RateLimitError, Snapshot
from equicast_market.config import QUOTE_PATH
from equicast_market.providers.yfinance.snapshots import (
    QUOTE_FIELDS,
    _number,
    load_snapshots,
    snapshot_from_quote,
)

from .conftest import QUERY1, FakeYfData


class YFRateLimitError(Exception):
    """Same class name as the one yfinance raises."""


def _body(*quotes: Any) -> dict[str, Any]:
    return {"quoteResponse": {"result": list(quotes)}}


# --- constants ----------------------------------------------------------------------------------


def test_path_and_fields() -> None:
    assert QUOTE_PATH == "/v7/finance/quote"
    assert QUOTE_FIELDS.split(",") == [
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
    ]


# --- _number ------------------------------------------------------------------------------------


@pytest.mark.parametrize(("value", "expected"), [(1, 1.0), (0, 0.0), (-2.5, -2.5), (1e20, 1e20)])
def test_number_returns_a_float(value: Any, expected: float) -> None:
    assert _number(value) == expected
    assert type(_number(value)) is float


@pytest.mark.parametrize("value", [None, True, False, "1", float("nan"), [1], {"a": 1}])
def test_number_refuses_other_values(value: Any) -> None:
    assert _number(value) is None


# --- snapshot_from_quote ------------------------------------------------------------------------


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


# --- load_snapshots -----------------------------------------------------------------------------


def test_snapshots_are_listed(yf_data: type[FakeYfData]) -> None:
    yf_data.script = [_body({"symbol": "AAPL", "regularMarketPrice": 1.0}, {"symbol": "MSFT"})]
    assert load_snapshots(["AAPL", "MSFT"]) == [Snapshot("AAPL", price=1.0), Snapshot("MSFT")]


def test_one_request_asks_for_all_symbols(yf_data: type[FakeYfData]) -> None:
    yf_data.script = [_body()]
    load_snapshots(["AAPL", "MSFT", "SAP.DE"])
    assert yf_data.calls == [
        (f"{QUERY1}{QUOTE_PATH}", {"symbols": "AAPL,MSFT,SAP.DE", "fields": QUOTE_FIELDS})
    ]


def test_unknown_symbols_are_left_out(yf_data: type[FakeYfData]) -> None:
    yf_data.script = [_body({"symbol": "AAPL"})]
    assert [s.symbol for s in load_snapshots(["AAPL", "NOPE"])] == ["AAPL"]


def test_quotes_without_a_symbol_are_left_out(yf_data: type[FakeYfData]) -> None:
    yf_data.script = [_body({"symbol": ""}, {"regularMarketPrice": 1}, {"symbol": "A"})]
    assert [s.symbol for s in load_snapshots(["A"])] == ["A"]


@pytest.mark.parametrize("result", [None, []])
def test_no_result_gives_an_empty_list(yf_data: type[FakeYfData], result: Any) -> None:
    yf_data.script = [{"quoteResponse": {"result": result}}]
    assert load_snapshots(["A"]) == []


@pytest.mark.parametrize("body", [{}, {"quoteResponse": None}, None, "text", {"quoteResponse": {}}])
def test_an_unusable_body_raises(yf_data: type[FakeYfData], body: Any) -> None:
    yf_data.script = [body]
    with pytest.raises(MarketDataError, match="could not load quotes"):
        load_snapshots(["A"])


def test_a_vendor_failure_raises_and_is_logged(
    yf_data: type[FakeYfData], caplog: pytest.LogCaptureFixture
) -> None:
    error = OSError("down")
    yf_data.script = [error]
    with (
        caplog.at_level(logging.WARNING, logger="equicast.market"),
        pytest.raises(MarketDataError) as caught,
    ):
        load_snapshots(["A", "B"])
    assert caught.value.__cause__ is error
    assert not isinstance(caught.value, RateLimitError)
    assert any(record.levelno == logging.ERROR for record in caplog.records)


def test_a_rate_limit_raises_a_rate_limit_error(
    yf_data: type[FakeYfData], caplog: pytest.LogCaptureFixture
) -> None:
    error = YFRateLimitError("slow down")
    yf_data.script = [error]
    with (
        caplog.at_level(logging.WARNING, logger="equicast.market"),
        pytest.raises(RateLimitError) as caught,
    ):
        load_snapshots(["A"])
    assert caught.value.__cause__ is error
    assert [record.levelno for record in caplog.records] == [logging.WARNING]


@pytest.mark.parametrize("message", ["HTTP 429", "Too Many Requests"])
def test_a_rate_limit_is_detected_by_message(yf_data: type[FakeYfData], message: str) -> None:
    yf_data.script = [Exception(message)]
    with pytest.raises(RateLimitError):
        load_snapshots(["A"])


def test_there_is_no_retry(yf_data: type[FakeYfData]) -> None:
    yf_data.script = [OSError("x"), _body({"symbol": "A"})]
    with pytest.raises(MarketDataError):
        load_snapshots(["A"])
    assert len(yf_data.calls) == 1
