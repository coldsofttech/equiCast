from __future__ import annotations

import dataclasses

import pytest

from equicast.models import GeneralSettings
from equicast.models import settings as settings_models
from equicast.models.settings import Choice, Currency, IncomeTaxBand


def test_currency() -> None:
    currency = Currency("GBP", "British pound", "£")
    assert (currency.code, currency.name, currency.symbol) == ("GBP", "British pound", "£")


def test_choice() -> None:
    choice = Choice("ISA", "Individual Savings Account")
    assert (choice.code, choice.name) == ("ISA", "Individual Savings Account")


def test_income_tax_band() -> None:
    band = IncomeTaxBand("basic", "Basic rate", 20)
    assert (band.code, band.name, band.rate) == ("basic", "Basic rate", 20)


@pytest.mark.parametrize(
    ("model", "fields"),
    [
        (Currency, ["code", "name", "symbol"]),
        (Choice, ["code", "name"]),
        (IncomeTaxBand, ["code", "name", "rate"]),
        (
            GeneralSettings,
            [
                "currency",
                "transaction_type",
                "tax_residency",
                "income_tax_band",
                "page_size",
                "holding_card_style",
                "dashboard_accounts_sort",
                "dashboard_goals_sort",
            ],
        ),
    ],
)
def test_field_names_in_order(model: type, fields: list[str]) -> None:
    assert [f.name for f in dataclasses.fields(model)] == fields


@pytest.mark.parametrize(
    ("model", "args"),
    [(Currency, ("GBP", "name")), (Choice, ("ISA",)), (IncomeTaxBand, ("basic", "Basic"))],
)
def test_catalogue_entries_need_every_field(model: type, args: tuple[object, ...]) -> None:
    with pytest.raises(TypeError):
        model(*args)


@pytest.mark.parametrize(
    "instance",
    [
        Currency("GBP", "British pound", "£"),
        Choice("ISA", "Individual Savings Account"),
        IncomeTaxBand("basic", "Basic rate", 20),
        GeneralSettings(),
    ],
)
def test_they_are_frozen_hashable_and_comparable(instance: object) -> None:
    field = dataclasses.fields(instance)[0].name  # type: ignore[arg-type]
    with pytest.raises(dataclasses.FrozenInstanceError):
        setattr(instance, field, "changed")
    assert instance == dataclasses.replace(instance)  # type: ignore[type-var]
    assert hash(instance) == hash(dataclasses.replace(instance))  # type: ignore[type-var]


def test_the_general_defaults() -> None:
    settings = GeneralSettings()
    assert settings.currency == "GBP"
    assert settings.transaction_type == "average_cost"
    assert settings.tax_residency == "UK"
    assert settings.income_tax_band == "basic"


def test_the_general_settings_can_be_set_positionally() -> None:
    settings = GeneralSettings("USD", "per_transaction", "UK", "higher")
    assert (settings.currency, settings.transaction_type) == ("USD", "per_transaction")
    assert (settings.tax_residency, settings.income_tax_band) == ("UK", "higher")


def test_different_settings_are_not_equal() -> None:
    assert GeneralSettings() != GeneralSettings(currency="USD")


def test_the_package_exports_the_models() -> None:
    assert sorted(settings_models.__all__) == [
        "Choice",
        "Currency",
        "GeneralSettings",
        "IncomeTaxBand",
        "MarketSettings",
        "NewsWindow",
    ]
    assert all(hasattr(settings_models, name) for name in settings_models.__all__)
