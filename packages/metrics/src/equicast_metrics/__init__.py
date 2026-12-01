"""Growth and risk figures calculated from a price history."""

from __future__ import annotations

__version__ = "0.1.0"

from importlib import import_module
from typing import TYPE_CHECKING, Any

from equicast_metrics import logs as _logs  # noqa: F401  (attaches the NullHandler)

if TYPE_CHECKING:
    from equicast_metrics.annualized_volatility import AnnualizedVolatility
    from equicast_metrics.buy_sell_pressure import BuySellPressure
    from equicast_metrics.cagr import CAGR
    from equicast_metrics.config import CAGR_YEARS, PRESSURE_YEARS, TRADING_DAYS_PER_YEAR
    from equicast_metrics.dividend_frequency import DividendFrequency
    from equicast_metrics.errors import MetricsError, MetricsInputError
    from equicast_metrics.max_drawdown import MaxDrawdown
    from equicast_metrics.models import Metric
    from equicast_metrics.sharpe_ratio import SharpeRatio
    from equicast_metrics.trailing_range import TrailingRange

# Each public name and the module it lives in, imported on first use.
_EXPORTS = {
    "CAGR": "cagr",
    "CAGR_YEARS": "config",
    "PRESSURE_YEARS": "config",
    "TRADING_DAYS_PER_YEAR": "config",
    "AnnualizedVolatility": "annualized_volatility",
    "BuySellPressure": "buy_sell_pressure",
    "DividendFrequency": "dividend_frequency",
    "MaxDrawdown": "max_drawdown",
    "Metric": "models",
    "MetricsError": "errors",
    "MetricsInputError": "errors",
    "SharpeRatio": "sharpe_ratio",
    "TrailingRange": "trailing_range",
}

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
    "MetricsError",
    "MetricsInputError",
    "SharpeRatio",
    "TrailingRange",
]


def __getattr__(name: str) -> Any:
    module = _EXPORTS.get(name)
    if module is None:
        raise AttributeError(f"module {__name__!r} has no attribute {name!r}")
    value = getattr(import_module(f"equicast_metrics.{module}"), name)
    globals()[name] = value
    return value


def __dir__() -> list[str]:
    return sorted([*globals(), *_EXPORTS])
