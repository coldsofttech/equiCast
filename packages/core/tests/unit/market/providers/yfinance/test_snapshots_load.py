"""More snapshots tests: load."""

import logging
from typing import Any

import pytest

from equicast.errors import MarketDataError, RateLimitError
from equicast.market import Snapshot
from equicast.market._settings import _QUOTE_FIELDS, _QUOTE_PATH
from equicast.market.providers.yfinance.snapshots import _load_snapshots

from .conftest import QUERY1, FakeYfData


class YFRateLimitError(Exception):
    """Same class name as the one yfinance raises."""


def _body(*quotes: Any) -> dict[str, Any]:
    return {"quoteResponse": {"result": list(quotes)}}


def test_snapshots_are_listed(yf_data: type[FakeYfData]) -> None:
    yf_data.script = [_body({"symbol": "AAPL", "regularMarketPrice": 1.0}, {"symbol": "MSFT"})]
    assert _load_snapshots(["AAPL", "MSFT"]) == [Snapshot("AAPL", price=1.0), Snapshot("MSFT")]


def test_one_request_asks_for_all_symbols(yf_data: type[FakeYfData]) -> None:
    yf_data.script = [_body()]
    _load_snapshots(["AAPL", "MSFT", "SAP.DE"])
    assert yf_data.calls == [
        (f"{QUERY1}{_QUOTE_PATH}", {"symbols": "AAPL,MSFT,SAP.DE", "fields": _QUOTE_FIELDS})
    ]


def test_unknown_symbols_are_left_out(yf_data: type[FakeYfData]) -> None:
    yf_data.script = [_body({"symbol": "AAPL"})]
    assert [s.symbol for s in _load_snapshots(["AAPL", "NOPE"])] == ["AAPL"]


def test_quotes_without_a_symbol_are_left_out(yf_data: type[FakeYfData]) -> None:
    yf_data.script = [_body({"symbol": ""}, {"regularMarketPrice": 1}, {"symbol": "A"})]
    assert [s.symbol for s in _load_snapshots(["A"])] == ["A"]


@pytest.mark.parametrize("result", [None, []])
def test_no_result_gives_an_empty_list(yf_data: type[FakeYfData], result: Any) -> None:
    yf_data.script = [{"quoteResponse": {"result": result}}]
    assert _load_snapshots(["A"]) == []


@pytest.mark.parametrize("body", [{}, {"quoteResponse": None}, None, "text", {"quoteResponse": {}}])
def test_an_unusable_body_raises(yf_data: type[FakeYfData], body: Any) -> None:
    yf_data.script = [body]
    with pytest.raises(MarketDataError, match="could not load quotes"):
        _load_snapshots(["A"])


def test_a_vendor_failure_raises_and_is_logged(
    yf_data: type[FakeYfData], caplog: pytest.LogCaptureFixture
) -> None:
    error = OSError("down")
    yf_data.script = [error]
    with (
        caplog.at_level(logging.WARNING, logger="equicast.market"),
        pytest.raises(MarketDataError) as caught,
    ):
        _load_snapshots(["A", "B"])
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
        _load_snapshots(["A"])
    assert caught.value.__cause__ is error
    assert [record.levelno for record in caplog.records] == [logging.WARNING]


@pytest.mark.parametrize("message", ["HTTP 429", "Too Many Requests"])
def test_a_rate_limit_is_detected_by_message(yf_data: type[FakeYfData], message: str) -> None:
    yf_data.script = [Exception(message)]
    with pytest.raises(RateLimitError):
        _load_snapshots(["A"])


def test_there_is_no_retry(yf_data: type[FakeYfData]) -> None:
    yf_data.script = [OSError("x"), _body({"symbol": "A"})]
    with pytest.raises(MarketDataError):
        _load_snapshots(["A"])
    assert len(yf_data.calls) == 1
