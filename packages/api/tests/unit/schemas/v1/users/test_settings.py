"""Tests for the settings models."""

import pytest
from pydantic import ValidationError

from equicast_api._schemas._v1 import (
    SettingsUpdate,
)

SETTINGS = {
    "currency": "USD",
    "transaction_type": "per_transaction",
    "tax_residency": "UK",
    "income_tax_band": "higher",
}


@pytest.mark.filterwarnings("ignore::DeprecationWarning")
def test_settings_have_defaults_for_the_market_part() -> None:
    body = SettingsUpdate(**SETTINGS)  # type: ignore[arg-type]
    assert (
        body.news_days,
        body.market_provider,
        body.live_refresh_minutes,
        body.default_period,
    ) == (
        30,
        "yahoo_finance",
        5,
        "MAX",
    )


def test_the_screener_choice_is_optional() -> None:
    assert SettingsUpdate(**SETTINGS).screener_show_all is None  # type: ignore[arg-type]
    assert SettingsUpdate(**SETTINGS, screener_show_all=True).screener_show_all is True  # type: ignore[arg-type]


@pytest.mark.parametrize("field", list(SETTINGS))
def test_the_general_settings_are_required(field: str) -> None:
    data = {k: v for k, v in SETTINGS.items() if k != field}
    with pytest.raises(ValidationError):
        SettingsUpdate(**data)  # type: ignore[arg-type]


@pytest.mark.parametrize(
    ("field", "good", "bad"),
    [
        ("currency", ["GBP", "USD", "EUR", "INR"], ["JPY", "gbp", ""]),
        ("transaction_type", ["average_cost", "per_transaction"], ["fifo", "Average_Cost"]),
        ("tax_residency", ["UK"], ["US", "uk"]),
        ("income_tax_band", ["basic", "higher", "additional"], ["super", "BASIC"]),
        ("news_days", [7, 14, 30, 60, 90], [0, 1, 8, 365]),
        ("market_provider", ["yahoo_finance"], ["bloomberg", ""]),
        (
            "default_period",
            ["1D", "1W", "1M", "3M", "6M", "YTD", "1Y", "2Y", "3Y", "5Y", "10Y", "MAX"],
            ["5D", "max", ""],
        ),
    ],
)
def test_each_choice_accepts_only_its_values(
    field: str, good: list[object], bad: list[object]
) -> None:
    for value in good:
        SettingsUpdate(**{**SETTINGS, field: value})  # type: ignore[arg-type]
    for value in bad:
        with pytest.raises(ValidationError):
            SettingsUpdate(**{**SETTINGS, field: value})  # type: ignore[arg-type]


@pytest.mark.filterwarnings("ignore::DeprecationWarning")
@pytest.mark.parametrize("minutes", [1, 30, 60])
def test_a_refresh_rate_inside_the_range(minutes: int) -> None:
    assert SettingsUpdate(**SETTINGS, live_refresh_minutes=minutes).live_refresh_minutes == minutes  # type: ignore[arg-type]


@pytest.mark.parametrize("minutes", [0, -1, 61])
def test_a_refresh_rate_outside_the_range(minutes: int) -> None:
    with pytest.raises(ValidationError):
        SettingsUpdate(**SETTINGS, live_refresh_minutes=minutes)  # type: ignore[arg-type]


def test_the_choices_match_the_library_catalogue() -> None:
    from equicast.choices import (
        CURRENCY_CODES,
        INCOME_TAX_BAND_CODES,
        NEWS_DAY_VALUES,
        PRICE_PERIOD_CODES,
        TAX_RESIDENCY_CODES,
        TRANSACTION_TYPE_CODES,
    )

    properties = SettingsUpdate.model_json_schema()["properties"]
    assert properties["currency"]["enum"] == list(CURRENCY_CODES)
    assert properties["transaction_type"]["enum"] == list(TRANSACTION_TYPE_CODES)
    assert properties["tax_residency"]["enum"] == list(TAX_RESIDENCY_CODES)
    assert properties["income_tax_band"]["enum"] == list(INCOME_TAX_BAND_CODES)
    assert properties["news_days"]["enum"] == list(NEWS_DAY_VALUES)
    assert properties["default_period"]["enum"] == list(PRICE_PERIOD_CODES)


@pytest.mark.parametrize(
    "field", ["currency", "transaction_type", "tax_residency", "income_tax_band", "default_period"]
)
def test_a_value_outside_the_choices_is_refused(field: str) -> None:
    with pytest.raises(ValidationError):
        SettingsUpdate(**{**SETTINGS, field: "nope"})  # type: ignore[arg-type]
