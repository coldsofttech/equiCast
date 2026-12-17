"""The choices offered by the settings, served under ``/api/v1/settings``."""

from fastapi import APIRouter

from equicast_api._schemas._v1 import SettingsOptionsResponse

router = APIRouter(prefix="/settings", tags=["settings"])


@router.get("/options", summary="List the settings choices")
def options() -> SettingsOptionsResponse:
    """Return the choices an account can make for its settings."""
    from equicast.choices import (
        ACCOUNT_TYPES,
        CURRENCIES,
        INCOME_TAX_BANDS,
        NEWS_DAYS,
        PAGE_SIZES,
        PRICE_PERIODS,
        TAX_RESIDENCIES,
        TRANSACTION_TYPES,
    )

    from equicast_api._schemas._v1 import (
        ChoiceResponse,
        CurrencyResponse,
        IncomeTaxBandResponse,
        NewsWindowResponse,
    )

    return SettingsOptionsResponse(
        currencies=[
            CurrencyResponse(code=item.code, name=item.name, symbol=item.symbol)
            for item in CURRENCIES
        ],
        transaction_types=[
            ChoiceResponse(code=item.code, name=item.name) for item in TRANSACTION_TYPES
        ],
        tax_residencies=[
            ChoiceResponse(code=item.code, name=item.name) for item in TAX_RESIDENCIES
        ],
        income_tax_bands=[
            IncomeTaxBandResponse(code=band.code, name=band.name, rate=band.rate)
            for band in INCOME_TAX_BANDS
        ],
        news_days=[NewsWindowResponse(days=item.days, name=item.name) for item in NEWS_DAYS],
        price_periods=[ChoiceResponse(code=item.code, name=item.name) for item in PRICE_PERIODS],
        account_types=[ChoiceResponse(code=item.code, name=item.name) for item in ACCOUNT_TYPES],
        page_sizes=list(PAGE_SIZES),
    )
