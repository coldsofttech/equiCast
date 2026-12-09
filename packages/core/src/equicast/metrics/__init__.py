"""Growth and risk measures worked out from a price history."""

from __future__ import annotations

from typing import TYPE_CHECKING

from equicast._lazy import lazy

if TYPE_CHECKING:
    from equicast_metrics import (
        CAGR,
        CAGR_YEARS,
        PRESSURE_YEARS,
        TRADING_DAYS_PER_YEAR,
        AnnualizedVolatility,
        BuySellPressure,
        DividendFrequency,
        MaxDrawdown,
        Metric,
        SharpeRatio,
        TrailingRange,
    )

__all__ = [
    "CAGR",
    "CAGR_YEARS",
    "PRESSURE_YEARS",
    "TRADING_DAYS_PER_YEAR",
    "AnnualizedVolatility",
    "BuySellPressure",
    "DividendFrequency",
    "MaxDrawdown",
    "Metric",
    "SharpeRatio",
    "TrailingRange",
]

_EXPORTS: dict[str, str | tuple[str, str]] = {
    "AnnualizedVolatility": "equicast_metrics",
    "BuySellPressure": "equicast_metrics",
    "CAGR": "equicast_metrics",
    "CAGR_YEARS": "equicast_metrics",
    "DividendFrequency": "equicast_metrics",
    "MaxDrawdown": "equicast_metrics",
    "Metric": "equicast_metrics",
    "PRESSURE_YEARS": "equicast_metrics",
    "SharpeRatio": "equicast_metrics",
    "TRADING_DAYS_PER_YEAR": "equicast_metrics",
    "TrailingRange": "equicast_metrics",
}

__getattr__, __dir__ = lazy(__name__, _EXPORTS, __all__)
