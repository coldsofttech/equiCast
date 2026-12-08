import pytest

from equicast_screener._currencies import (
    _DOLLAR,
    _MINOR_DIVISORS,
    _MINOR_UNITS,
    _major_unit,
    _rate_symbol,
)


def test_the_dollar_is_usd() -> None:
    assert _DOLLAR == "USD"


def test_every_minor_unit_has_a_divisor_and_the_other_way_round() -> None:
    assert set(_MINOR_UNITS) == set(_MINOR_DIVISORS)


def test_minor_units_are_a_hundredth_or_a_thousandth_of_the_main_one() -> None:
    assert set(_MINOR_DIVISORS.values()) <= {100, 1000}
    assert _MINOR_DIVISORS["GBp"] == 100
    assert _MINOR_DIVISORS["KWF"] == 1000


@pytest.mark.parametrize(
    ("minor", "main"),
    [("GBp", "GBP"), ("GBX", "GBP"), ("ZAc", "ZAR"), ("ILA", "ILS"), ("KWF", "KWD")],
)
def test_a_minor_unit_maps_to_its_main_currency(minor: str, main: str) -> None:
    assert _major_unit(minor) == main


@pytest.mark.parametrize("currency", ["USD", "EUR", "GBP", "JPY", "XYZ", ""])
def test_any_other_currency_is_its_own_main_unit(currency: str) -> None:
    assert _major_unit(currency) == currency


def test_main_currencies_are_not_mistaken_for_minor_ones() -> None:
    assert not set(_MINOR_UNITS.values()) & set(_MINOR_UNITS)


@pytest.mark.parametrize(
    ("currency", "symbol"),
    [
        ("EUR", "EURUSD=X"),
        ("GBP", "GBPUSD=X"),
        ("GBp", "GBPUSD=X"),
        ("GBX", "GBPUSD=X"),
        ("ZAc", "ZARUSD=X"),
        ("KWF", "KWDUSD=X"),
    ],
)
def test_rate_symbol_names_the_vendors_quote_for_a_main_unit_in_dollars(
    currency: str, symbol: str
) -> None:
    assert _rate_symbol(currency) == symbol


def test_the_dollars_own_rate_symbol() -> None:
    assert _rate_symbol(_DOLLAR) == "USDUSD=X"
