"""Tests for the market status and price models."""

from datetime import UTC, datetime

import pytest
from pydantic import ValidationError

from equicast_api._schemas._v1 import (
    HistoryResponse,
    IntradayResponse,
    LiveQuoteResponse,
    MarketStatusResponse,
)

NOW = datetime(2026, 3, 2, 12, tzinfo=UTC)


def test_history_is_parallel_lists() -> None:
    body = HistoryResponse(dates=["2026-03-02"], open=[1], high=[2], low=[0.5], close=[1.5])
    assert body.model_dump() == {
        "dates": ["2026-03-02"],
        "open": [1.0],
        "high": [2.0],
        "low": [0.5],
        "close": [1.5],
    }


def test_history_needs_every_list() -> None:
    with pytest.raises(ValidationError):
        HistoryResponse(dates=[], open=[], high=[], low=[])  # type: ignore[call-arg]


def test_history_does_not_check_the_lists_have_the_same_length() -> None:
    assert HistoryResponse(dates=["a"], open=[], high=[], low=[], close=[]).dates == ["a"]


def test_intraday_session_is_optional() -> None:
    body = IntradayResponse(times=[], open=[], high=[], low=[], close=[])
    assert (body.session_start, body.session_end) == (None, None)
    with_session = IntradayResponse(
        times=[], open=[], high=[], low=[], close=[], session_start=NOW, session_end=NOW
    )
    assert with_session.session_start == NOW


@pytest.mark.parametrize("state", [True, False, None])
def test_the_market_status_may_be_unknown(state: bool | None) -> None:
    assert MarketStatusResponse(open=state).open is state


def test_the_market_status_must_be_given() -> None:
    with pytest.raises(ValidationError):
        MarketStatusResponse()  # type: ignore[call-arg]


def test_a_live_price_must_say_every_part_even_when_empty() -> None:
    body = LiveQuoteResponse(price=None, previous_close=None, change_percent=None, updated=None)
    assert body.currency == ""
    with pytest.raises(ValidationError):
        LiveQuoteResponse(price=1.0)  # type: ignore[call-arg]


def test_a_live_price() -> None:
    body = LiveQuoteResponse(
        price=110, previous_close=100, change_percent=0.1, currency="USD", updated=NOW
    )
    assert (body.price, body.updated) == (110.0, NOW)
