import pytest
from pydantic import ValidationError

from equicast_api._schemas._v1 import HoldingCreate, HoldingResponse


def test_a_holding_needs_only_a_ticker() -> None:
    assert HoldingCreate(ticker="AAPL").model_dump() == {
        "ticker": "AAPL",
        "name": "",
        "exchange": "",
        "instrument_type": "",
        "website": "",
        "quantity": 0,
        "average_price": 0,
    }


def test_the_ticker_is_required() -> None:
    with pytest.raises(ValidationError):
        HoldingCreate()  # type: ignore[call-arg]


@pytest.mark.parametrize(
    ("field", "limit"),
    [("ticker", 20), ("name", 253), ("exchange", 253), ("instrument_type", 253), ("website", 253)],
)
def test_each_text_is_limited(field: str, limit: int) -> None:
    HoldingCreate(**{"ticker": "T", field: "x" * limit})  # type: ignore[arg-type]
    with pytest.raises(ValidationError):
        HoldingCreate(**{"ticker": "T", field: "x" * (limit + 1)})  # type: ignore[arg-type]


@pytest.mark.parametrize("field", ["quantity", "average_price"])
def test_numbers_may_be_zero_or_fractional(field: str) -> None:
    assert getattr(HoldingCreate(ticker="T", **{field: 0}), field) == 0  # type: ignore[arg-type]
    assert getattr(HoldingCreate(ticker="T", **{field: 0.000001}), field) == 0.000001  # type: ignore[arg-type]


@pytest.mark.parametrize("field", ["quantity", "average_price"])
@pytest.mark.parametrize("value", [-1, -0.0001, "many"])
def test_numbers_must_not_be_negative(field: str, value: object) -> None:
    with pytest.raises(ValidationError):
        HoldingCreate(ticker="T", **{field: value})  # type: ignore[arg-type]


def test_a_holding_response_hides_the_website_behind_an_icon_link() -> None:
    assert "website" not in HoldingResponse.model_fields
    body = HoldingResponse(id=1, ticker="AAPL", quantity=2, average_price=3)
    assert body.model_dump() == {
        "id": 1,
        "ticker": "AAPL",
        "name": "",
        "exchange": "",
        "instrument_type": "",
        "icon_url": None,
        "quantity": 2.0,
        "average_price": 3.0,
        "currency": "",
        "price": None,
        "value": 0,
        "profit": 0,
        "profit_pct": 0,
        "base_currency": "",
        "base_price": None,
        "base_average_price": None,
        "base_cost": None,
        "base_approximate": False,
        "delisted": False,
    }


def test_a_holding_response_needs_its_numbers() -> None:
    with pytest.raises(ValidationError):
        HoldingResponse(id=1, ticker="AAPL")  # type: ignore[call-arg]
