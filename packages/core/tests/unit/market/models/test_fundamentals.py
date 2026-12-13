import dataclasses

import pytest

from equicast.market._models import Fundamentals

NUMERIC_FUNDAMENTALS = [
    f.name
    for f in dataclasses.fields(Fundamentals)
    if f.name not in {"currency", "dividends_last_year"}
]


def test_fundamentals_defaults() -> None:
    fundamentals = Fundamentals()
    assert fundamentals.currency == ""
    assert fundamentals.dividends_last_year == 0


@pytest.mark.parametrize("field", NUMERIC_FUNDAMENTALS)
def test_fundamentals_figures_default_to_missing(field: str) -> None:
    assert getattr(Fundamentals(), field) is None


def test_fundamentals_has_expected_figures() -> None:
    assert {"price", "market_cap", "trailing_pe", "beta", "year_high", "day_low"} <= set(
        NUMERIC_FUNDAMENTALS
    )


def test_fundamentals_accepts_values() -> None:
    fundamentals = Fundamentals(
        currency="USD", price=10.0, market_cap=1e9, dividends_last_year=4, year_high=12.5
    )
    assert fundamentals.price == 10.0
    assert fundamentals.dividends_last_year == 4
    assert fundamentals.year_high == 12.5


def test_fundamentals_is_immutable() -> None:
    with pytest.raises(dataclasses.FrozenInstanceError):
        Fundamentals().price = 1.0  # type: ignore[misc]
