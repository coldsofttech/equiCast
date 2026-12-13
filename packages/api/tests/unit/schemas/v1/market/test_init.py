import pytest
from pydantic import ValidationError

from equicast_api._schemas._v1 import InstrumentResponse


def test_an_instrument_needs_only_a_symbol() -> None:
    assert InstrumentResponse(symbol="AAPL").model_dump() == {
        "symbol": "AAPL",
        "name": "",
        "exchange": "",
        "instrument_type": "",
        "website": "",
        "icon_url": None,
    }


def test_the_symbol_is_required() -> None:
    with pytest.raises(ValidationError):
        InstrumentResponse()  # type: ignore[call-arg]


def test_every_field_can_be_set() -> None:
    body = InstrumentResponse(
        symbol="AAPL",
        name="Apple Inc.",
        exchange="NASDAQ",
        instrument_type="Equity",
        website="https://www.apple.com",
        icon_url="/api/v1/market/icon?website=x",
    )
    assert body.icon_url == "/api/v1/market/icon?website=x"
