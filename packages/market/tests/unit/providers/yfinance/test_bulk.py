"""The shared request, its retries and the limits."""

import logging

import pytest

from equicast_market import MarketDataError, RateLimitError
from equicast_market.config._settings import (
    _BULK_RETRIES,
    _BULK_RETRY_SECONDS,
    _CHART_PATH,
    _HISTORY_DAYS,
    _SUMMARY_PATH,
)
from equicast_market.providers.yfinance._bulk import _get

from .bulk_helpers import YFRateLimitError
from .conftest import QUERY1, FakeYfData

pytestmark = pytest.mark.usefixtures("yf_data", "sleeps")


def test_paths_and_limits() -> None:
    assert _SUMMARY_PATH == "/v10/finance/quoteSummary/"
    assert _CHART_PATH == "/v8/finance/chart/"
    assert _HISTORY_DAYS == 400
    assert _BULK_RETRIES == 2


def test_get_returns_the_body(yf_data: type[FakeYfData]) -> None:
    yf_data.script = [{"a": 1}]
    assert _get("/p/", "AAPL", {"x": 1}) == {"a": 1}


def test_get_builds_the_url_and_passes_params(yf_data: type[FakeYfData]) -> None:
    yf_data.script = [{}]
    _get("/p/", "AAPL", {"x": 1})
    assert yf_data.calls == [(f"{QUERY1}/p/AAPL", {"x": 1})]


@pytest.mark.parametrize(
    ("symbol", "encoded"),
    [
        ("^GSPC", "^GSPC"),
        ("EURUSD=X", "EURUSD=X"),
        ("BRK-B", "BRK-B"),
        ("SAP.DE", "SAP.DE"),
        ("A/B", "A%2FB"),
        ("a b", "a%20b"),
        ("a?b", "a%3Fb"),
    ],
)
def test_get_quotes_the_symbol(yf_data: type[FakeYfData], symbol: str, encoded: str) -> None:
    yf_data.script = [{}]
    _get("/p/", symbol, {})
    assert yf_data.calls[0][0] == f"{QUERY1}/p/{encoded}"


def test_get_returns_none_for_an_unknown_symbol(
    yf_data: type[FakeYfData], sleeps: list[float]
) -> None:
    yf_data.script = [Exception("HTTP Error 404: Not Found")]
    assert _get("/p/", "NOPE", {}) is None
    assert len(yf_data.calls) == 1
    assert sleeps == []


def test_get_raises_a_rate_limit_error_without_retrying(
    yf_data: type[FakeYfData], sleeps: list[float]
) -> None:
    error = YFRateLimitError("Too Many Requests")
    yf_data.script = [error]
    with pytest.raises(RateLimitError) as caught:
        _get("/p/", "AAPL", {})
    assert caught.value.__cause__ is error
    assert len(yf_data.calls) == 1
    assert sleeps == []


@pytest.mark.parametrize("message", ["HTTP 429", "Too Many Requests here"])
def test_get_detects_a_rate_limit_by_message(yf_data: type[FakeYfData], message: str) -> None:
    yf_data.script = [Exception(message)]
    with pytest.raises(RateLimitError):
        _get("/p/", "AAPL", {})


def test_get_retries_then_succeeds(yf_data: type[FakeYfData], sleeps: list[float]) -> None:
    yf_data.script = [OSError("reset"), OSError("reset"), {"ok": True}]
    assert _get("/p/", "AAPL", {}) == {"ok": True}
    assert len(yf_data.calls) == 3
    assert len(sleeps) == 2


def test_get_gives_up_after_the_retries(yf_data: type[FakeYfData], sleeps: list[float]) -> None:
    error = OSError("reset")
    yf_data.script = [error, error, error, {"never": "used"}]
    with pytest.raises(MarketDataError, match="could not load the figures") as caught:
        _get("/p/", "AAPL", {})
    assert caught.value.__cause__ is error
    assert len(yf_data.calls) == _BULK_RETRIES + 1
    assert len(sleeps) == _BULK_RETRIES


def test_get_pauses_grow_between_tries(
    yf_data: type[FakeYfData], sleeps: list[float], monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr("random.uniform", lambda low, high: 1.0)
    yf_data.script = [OSError("x"), OSError("x"), OSError("x")]
    with pytest.raises(MarketDataError):
        _get("/p/", "AAPL", {})
    assert sleeps == [_BULK_RETRY_SECONDS, _BULK_RETRY_SECONDS * 2]


def test_get_pause_is_jittered_between_half_and_full(
    yf_data: type[FakeYfData], sleeps: list[float]
) -> None:
    yf_data.script = [OSError("x"), {}]
    _get("/p/", "AAPL", {})
    assert _BULK_RETRY_SECONDS * 0.5 <= sleeps[0] <= _BULK_RETRY_SECONDS


def test_get_logs_retries_and_the_final_failure(
    yf_data: type[FakeYfData], caplog: pytest.LogCaptureFixture
) -> None:
    yf_data.script = [OSError("x")] * 3
    with caplog.at_level(logging.WARNING, logger="equicast.market"), pytest.raises(MarketDataError):
        _get("/p/", "AAPL", {})
    levels = [record.levelno for record in caplog.records]
    assert levels == [logging.WARNING, logging.WARNING, logging.ERROR]
