import pytest

from equicast.market._models import Instrument


def test_instrument_defaults() -> None:
    instrument = Instrument("AAPL")
    assert instrument.symbol == "AAPL"
    assert instrument.name == ""
    assert instrument.exchange == ""
    assert instrument.instrument_type == ""
    assert instrument.website == ""


def test_instrument_requires_symbol() -> None:
    with pytest.raises(TypeError):
        Instrument()  # type: ignore[call-arg]
