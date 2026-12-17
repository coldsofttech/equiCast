import pytest
from pydantic import ValidationError

from equicast_api._schemas._v1 import (
    ChoiceResponse,
    CurrencyResponse,
    IncomeTaxBandResponse,
    NewsWindowResponse,
    SettingsOptionsResponse,
)


def test_a_currency() -> None:
    assert CurrencyResponse(code="GBP", name="British pound", symbol="£").model_dump() == {
        "code": "GBP",
        "name": "British pound",
        "symbol": "£",
    }


def test_a_choice() -> None:
    assert ChoiceResponse(code="ISA", name="Individual Savings Account").code == "ISA"


def test_a_news_window() -> None:
    assert NewsWindowResponse(days=7, name="Last 7 days").days == 7


def test_an_income_tax_band_has_a_rate_in_percent() -> None:
    band = IncomeTaxBandResponse(code="basic", name="Basic rate", rate=20)
    assert band.rate == 20
    assert (
        "percent" in IncomeTaxBandResponse.model_json_schema()["properties"]["rate"]["description"]
    )


@pytest.mark.parametrize(
    ("model", "data"),
    [
        (CurrencyResponse, {"code": "GBP", "name": "x"}),
        (ChoiceResponse, {"code": "ISA"}),
        (NewsWindowResponse, {"days": 7}),
        (IncomeTaxBandResponse, {"code": "basic", "name": "Basic"}),
    ],
)
def test_every_field_is_required(model: type, data: dict[str, object]) -> None:
    with pytest.raises(ValidationError):
        model(**data)


def test_the_days_and_the_rate_must_be_whole_numbers() -> None:
    with pytest.raises(ValidationError):
        NewsWindowResponse(days="soon", name="x")  # type: ignore[arg-type]
    with pytest.raises(ValidationError):
        IncomeTaxBandResponse(code="a", name="b", rate=1.5)  # type: ignore[arg-type]


def test_the_options_hold_eight_lists() -> None:
    assert list(SettingsOptionsResponse.model_fields) == [
        "currencies",
        "transaction_types",
        "tax_residencies",
        "income_tax_bands",
        "news_days",
        "price_periods",
        "account_types",
        "page_sizes",
    ]


def test_every_list_is_required() -> None:
    with pytest.raises(ValidationError):
        SettingsOptionsResponse()  # type: ignore[call-arg]


def test_the_options_round_trip() -> None:
    options = SettingsOptionsResponse(
        currencies=[CurrencyResponse(code="GBP", name="Pound", symbol="£")],
        transaction_types=[ChoiceResponse(code="a", name="A")],
        tax_residencies=[],
        income_tax_bands=[IncomeTaxBandResponse(code="b", name="B", rate=20)],
        news_days=[NewsWindowResponse(days=7, name="7")],
        price_periods=[],
        account_types=[],
        page_sizes=[10, 25],
    )
    assert SettingsOptionsResponse.model_validate(options.model_dump()) == options
