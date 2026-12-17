"""Models for ``/api/v1/settings``."""

from pydantic import BaseModel, Field


class CurrencyResponse(BaseModel):
    code: str = Field(description="ISO 4217 currency code.")
    name: str
    symbol: str


class ChoiceResponse(BaseModel):
    code: str
    name: str


class NewsWindowResponse(BaseModel):
    days: int
    name: str


class IncomeTaxBandResponse(BaseModel):
    code: str
    name: str
    rate: int = Field(description="Tax rate in percent.")


class SettingsOptionsResponse(BaseModel):
    currencies: list[CurrencyResponse]
    transaction_types: list[ChoiceResponse]
    tax_residencies: list[ChoiceResponse]
    income_tax_bands: list[IncomeTaxBandResponse]
    news_days: list[NewsWindowResponse]
    price_periods: list[ChoiceResponse]
    account_types: list[ChoiceResponse]
    page_sizes: list[int] = Field(description="The rows-per-page choices for a list.")
