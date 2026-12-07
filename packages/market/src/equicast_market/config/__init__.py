"""The market data settings."""

from importlib import import_module
from typing import TYPE_CHECKING, Any

if TYPE_CHECKING:
    from equicast_market.config.settings import (
        BASE_DELAY_SECONDS,
        BULK_RETRIES,
        BULK_RETRY_SECONDS,
        CHART_PATH,
        EARNINGS_LIMIT,
        FAVICON_URL,
        FUND_TYPES,
        HISTORY_DAYS,
        INTRADAY_PERIODS,
        ISIN_LENGTH,
        MAX_DELAY_SECONDS,
        MAX_ICON_BYTES,
        MAX_NEWS_IMAGE_BYTES,
        MAX_RETRIES,
        MIN_INTERVAL_SECONDS,
        MUTUAL_FUND,
        NEWS_COUNT,
        QUOTE_PATH,
        SUMMARY_PATH,
        TIMEOUT_SECONDS,
        UNSUPPORTED_TYPES,
        CacheTtls,
    )

__all__ = [
    "BASE_DELAY_SECONDS",
    "BULK_RETRIES",
    "BULK_RETRY_SECONDS",
    "CHART_PATH",
    "EARNINGS_LIMIT",
    "FAVICON_URL",
    "FUND_TYPES",
    "HISTORY_DAYS",
    "INTRADAY_PERIODS",
    "ISIN_LENGTH",
    "MAX_DELAY_SECONDS",
    "MAX_ICON_BYTES",
    "MAX_NEWS_IMAGE_BYTES",
    "MAX_RETRIES",
    "MIN_INTERVAL_SECONDS",
    "MUTUAL_FUND",
    "NEWS_COUNT",
    "QUOTE_PATH",
    "SUMMARY_PATH",
    "TIMEOUT_SECONDS",
    "UNSUPPORTED_TYPES",
    "CacheTtls",
]


def __getattr__(name: str) -> Any:
    if name in __all__:
        return getattr(import_module("equicast_market.config.settings"), name)
    raise AttributeError(f"module {__name__!r} has no attribute {name!r}")
