from __future__ import annotations

import dataclasses
from typing import Any

import pytest

from equicast._config import _choices as choices
from equicast._config._choices import (
    ACCOUNT_TYPE_CODES,
    ACCOUNT_TYPES,
    CURRENCIES,
    CURRENCY_CODES,
    INCOME_TAX_BAND_CODES,
    INCOME_TAX_BANDS,
    TAX_RESIDENCIES,
    TAX_RESIDENCY_CODES,
    TRANSACTION_TYPE_CODES,
    TRANSACTION_TYPES,
    _validate_general,
)
from equicast.errors import ValidationError
from equicast.models.settings import Choice, Currency, GeneralSettings, IncomeTaxBand

# --- the catalogue ------------------------------------------------------------------------------


def test_currencies() -> None:
    assert CURRENCY_CODES == ("GBP", "USD", "EUR", "INR")
    assert CURRENCIES[0] == Currency("GBP", "British pound", "£")
    assert all(isinstance(item, Currency) for item in CURRENCIES)
    assert [c.symbol for c in CURRENCIES] == ["£", "$", "€", "₹"]


def test_transaction_types() -> None:
    assert TRANSACTION_TYPE_CODES == ("average_cost", "per_transaction")
    assert TRANSACTION_TYPES[0] == Choice("average_cost", "Average cost")


def test_tax_residencies() -> None:
    assert TAX_RESIDENCY_CODES == ("UK",)
    assert (Choice("UK", "UK"),) == TAX_RESIDENCIES


def test_account_types() -> None:
    assert ACCOUNT_TYPE_CODES == ("ISA", "GIA", "SIPP", "LISA", "JISA")
    assert ACCOUNT_TYPES[0] == Choice("ISA", "Individual Savings Account")


def test_income_tax_bands() -> None:
    assert INCOME_TAX_BAND_CODES == ("basic", "higher", "additional")
    assert [(b.code, b.rate) for b in INCOME_TAX_BANDS] == [
        ("basic", 20),
        ("higher", 40),
        ("additional", 45),
    ]
    assert all(isinstance(band, IncomeTaxBand) for band in INCOME_TAX_BANDS)


@pytest.mark.parametrize(
    ("items", "codes"),
    [
        (CURRENCIES, CURRENCY_CODES),
        (TRANSACTION_TYPES, TRANSACTION_TYPE_CODES),
        (TAX_RESIDENCIES, TAX_RESIDENCY_CODES),
        (ACCOUNT_TYPES, ACCOUNT_TYPE_CODES),
        (INCOME_TAX_BANDS, INCOME_TAX_BAND_CODES),
    ],
)
def test_codes_follow_the_catalogue_order_and_are_unique(
    items: tuple[object, ...], codes: tuple[str, ...]
) -> None:
    assert codes == tuple(item.code for item in items)  # type: ignore[attr-defined]
    assert len(set(codes)) == len(codes)
    assert all(isinstance(code, str) and code for code in codes)


@pytest.mark.parametrize(
    "items", [CURRENCIES, TRANSACTION_TYPES, TAX_RESIDENCIES, ACCOUNT_TYPES, INCOME_TAX_BANDS]
)
def test_the_catalogue_is_a_tuple_of_named_choices(items: tuple[object, ...]) -> None:
    assert isinstance(items, tuple)
    assert items
    assert all(item.name for item in items)  # type: ignore[attr-defined]


def test_the_defaults_of_the_model_are_all_valid_choices() -> None:
    defaults = GeneralSettings()
    assert defaults.currency in CURRENCY_CODES
    assert defaults.transaction_type in TRANSACTION_TYPE_CODES
    assert defaults.tax_residency in TAX_RESIDENCY_CODES
    assert defaults.income_tax_band in INCOME_TAX_BAND_CODES


# --- validate_general ---------------------------------------------------------------------------


def test_the_defaults_are_valid() -> None:
    _validate_general(GeneralSettings())


@pytest.mark.parametrize("currency", CURRENCY_CODES)
def test_every_currency_is_valid(currency: str) -> None:
    _validate_general(GeneralSettings(currency=currency))


@pytest.mark.parametrize("kind", TRANSACTION_TYPE_CODES)
def test_every_transaction_type_is_valid(kind: str) -> None:
    _validate_general(GeneralSettings(transaction_type=kind))


@pytest.mark.parametrize("band", INCOME_TAX_BAND_CODES)
def test_every_income_tax_band_is_valid(band: str) -> None:
    _validate_general(GeneralSettings(income_tax_band=band))


@pytest.mark.parametrize(
    ("field", "value", "label"),
    [
        ("currency", "JPY", "currency"),
        ("currency", "gbp", "currency"),
        ("currency", "", "currency"),
        ("transaction_type", "fifo", "transaction type"),
        ("transaction_type", "Average_Cost", "transaction type"),
        ("tax_residency", "US", "tax residency"),
        ("tax_residency", "uk", "tax residency"),
        ("income_tax_band", "super", "income tax band"),
        ("income_tax_band", "BASIC", "income tax band"),
    ],
)
def test_a_value_outside_the_choices_is_refused(field: str, value: str, label: str) -> None:
    changes: dict[str, Any] = {field: value}
    settings = dataclasses.replace(GeneralSettings(), **changes)
    with pytest.raises(ValidationError, match=f"{label} must be one of: "):
        _validate_general(settings)


def test_the_error_lists_the_allowed_codes() -> None:
    with pytest.raises(ValidationError) as caught:
        _validate_general(GeneralSettings(currency="JPY"))
    assert str(caught.value) == "currency must be one of: GBP, USD, EUR, INR"


def test_the_first_bad_value_is_reported() -> None:
    settings = GeneralSettings(currency="JPY", transaction_type="fifo", tax_residency="US")
    with pytest.raises(ValidationError, match="currency must be"):
        _validate_general(settings)


def test_each_field_is_checked_when_the_earlier_ones_are_valid() -> None:
    with pytest.raises(ValidationError, match="transaction type"):
        _validate_general(GeneralSettings(transaction_type="fifo", tax_residency="US"))
    with pytest.raises(ValidationError, match="tax residency"):
        _validate_general(GeneralSettings(tax_residency="US", income_tax_band="x"))


def test_validate_returns_nothing() -> None:
    assert _validate_general(GeneralSettings()) is None  # type: ignore[func-returns-value]


def test_settings_are_immutable() -> None:
    with pytest.raises(dataclasses.FrozenInstanceError):
        GeneralSettings().currency = "USD"  # type: ignore[misc]


def test_the_module_exposes_the_general_validator() -> None:
    assert choices._validate_general is _validate_general
