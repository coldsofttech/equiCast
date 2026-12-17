"""The fixed lists a form offers: currencies, account types, tax bands, periods and more."""

from __future__ import annotations

from typing import TYPE_CHECKING

from equicast._lazy import lazy

if TYPE_CHECKING:
    from equicast._config._choices import (
        ACCOUNT_TYPE_CODES,
        ACCOUNT_TYPES,
        CURRENCIES,
        CURRENCY_CODES,
        INCOME_TAX_BAND_CODES,
        INCOME_TAX_BANDS,
        MARKET_PROVIDERS,
        MAX_LIVE_REFRESH_MINUTES,
        MIN_LIVE_REFRESH_MINUTES,
        NEWS_DAY_VALUES,
        NEWS_DAYS,
        PAGE_SIZES,
        PRICE_PERIOD_CODES,
        PRICE_PERIODS,
        TAX_RESIDENCIES,
        TAX_RESIDENCY_CODES,
        TRANSACTION_TYPE_CODES,
        TRANSACTION_TYPES,
    )

__all__ = [
    "ACCOUNT_TYPES",
    "ACCOUNT_TYPE_CODES",
    "CURRENCIES",
    "CURRENCY_CODES",
    "INCOME_TAX_BANDS",
    "INCOME_TAX_BAND_CODES",
    "MARKET_PROVIDERS",
    "MAX_LIVE_REFRESH_MINUTES",
    "MIN_LIVE_REFRESH_MINUTES",
    "NEWS_DAYS",
    "NEWS_DAY_VALUES",
    "PAGE_SIZES",
    "PRICE_PERIODS",
    "PRICE_PERIOD_CODES",
    "TAX_RESIDENCIES",
    "TAX_RESIDENCY_CODES",
    "TRANSACTION_TYPES",
    "TRANSACTION_TYPE_CODES",
]

_EXPORTS: dict[str, str | tuple[str, str]] = {
    "ACCOUNT_TYPES": "equicast._config._choices",
    "ACCOUNT_TYPE_CODES": "equicast._config._choices",
    "CURRENCIES": "equicast._config._choices",
    "CURRENCY_CODES": "equicast._config._choices",
    "INCOME_TAX_BANDS": "equicast._config._choices",
    "INCOME_TAX_BAND_CODES": "equicast._config._choices",
    "MARKET_PROVIDERS": "equicast._config._choices",
    "MAX_LIVE_REFRESH_MINUTES": "equicast._config._choices",
    "MIN_LIVE_REFRESH_MINUTES": "equicast._config._choices",
    "NEWS_DAYS": "equicast._config._choices",
    "NEWS_DAY_VALUES": "equicast._config._choices",
    "PAGE_SIZES": "equicast._config._choices",
    "PRICE_PERIODS": "equicast._config._choices",
    "PRICE_PERIOD_CODES": "equicast._config._choices",
    "TAX_RESIDENCIES": "equicast._config._choices",
    "TAX_RESIDENCY_CODES": "equicast._config._choices",
    "TRANSACTION_TYPES": "equicast._config._choices",
    "TRANSACTION_TYPE_CODES": "equicast._config._choices",
}

__getattr__, __dir__ = lazy(__name__, _EXPORTS, __all__)
