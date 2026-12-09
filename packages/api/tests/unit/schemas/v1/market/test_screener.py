"""The Screener's row, page, group and exchange models."""

import pytest
from pydantic import ValidationError

from equicast_api._schemas._v1 import (
    ExchangeResponse,
    GroupResponse,
    ScreenerResponse,
    ScreenerRowResponse,
    ScreenerStatusResponse,
)

ROW = {"symbol": "AAPL", "instrument_type": "EQUITY"}


def status(**fields: object) -> ScreenerStatusResponse:
    base = {"state": "idle", "done": 0, "total": 0, "ready": 0, "refresh_mode": "daily"}
    return ScreenerStatusResponse(**{**base, **fields})  # type: ignore[arg-type]


def test_a_row_needs_a_symbol_and_a_type() -> None:
    assert ScreenerRowResponse(**ROW).model_dump() == {  # type: ignore[arg-type]
        "symbol": "AAPL",
        "name": "",
        "instrument_type": "EQUITY",
        "exchange": "",
        "region": "",
        "currency": "",
        "price": None,
        "change_percent": None,
        "market_cap_usd": None,
        "pe_ratio": None,
        "dividend_yield": None,
        "icon_url": None,
        "cagr": None,
        "avg_volume": None,
        "volatility": None,
        "expiry": None,
        "in_scope": True,
        "trend": [],
    }


@pytest.mark.parametrize("missing", ["symbol", "instrument_type"])
def test_the_symbol_and_the_type_are_required(missing: str) -> None:
    data = {k: v for k, v in ROW.items() if k != missing}
    with pytest.raises(ValidationError):
        ScreenerRowResponse(**data)  # type: ignore[arg-type]


@pytest.mark.parametrize(
    ("field", "limit"),
    [
        ("symbol", 20),
        ("name", 200),
        ("instrument_type", 20),
        ("exchange", 50),
        ("region", 20),
        ("currency", 3),
    ],
)
def test_row_texts_are_limited(field: str, limit: int) -> None:
    ScreenerRowResponse(**{**ROW, field: "x" * limit})  # type: ignore[arg-type]
    with pytest.raises(ValidationError):
        ScreenerRowResponse(**{**ROW, field: "x" * (limit + 1)})  # type: ignore[arg-type]


def test_a_trend_has_at_most_600_weeks() -> None:
    assert len(ScreenerRowResponse(**ROW, trend=[1.0] * 600).trend) == 600  # type: ignore[arg-type]
    with pytest.raises(ValidationError):
        ScreenerRowResponse(**ROW, trend=[1.0] * 601)  # type: ignore[arg-type]


def test_the_default_trend_is_not_shared() -> None:
    first, second = ScreenerRowResponse(**ROW), ScreenerRowResponse(**ROW)  # type: ignore[arg-type]
    first.trend.append(1.0)
    assert second.trend == []


def test_a_page_of_rows_has_at_most_a_hundred() -> None:
    row = ScreenerRowResponse(**ROW)  # type: ignore[arg-type]
    assert ScreenerResponse(rows=[row] * 100, total=100).total == 100
    with pytest.raises(ValidationError):
        ScreenerResponse(rows=[row] * 101, total=101)
    assert ScreenerResponse(rows=[], total=0).rows == []


def test_a_page_needs_a_total() -> None:
    with pytest.raises(ValidationError):
        ScreenerResponse(rows=[])  # type: ignore[call-arg]


def test_a_group() -> None:
    assert GroupResponse(name="Technology", count=612).model_dump() == {
        "name": "Technology",
        "count": 612,
    }
    GroupResponse(name="n" * 100, count=0)
    with pytest.raises(ValidationError):
        GroupResponse(name="n" * 101, count=0)


def test_an_exchange() -> None:
    assert ExchangeResponse(code="NMS", count=1276).code == "NMS"
    with pytest.raises(ValidationError):
        ExchangeResponse(code="c" * 21, count=1)
