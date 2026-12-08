"""Growth and risk figures calculated from a price history."""

from __future__ import annotations

__version__ = "0.1.0"

import typing as _typing
from importlib import import_module as _import_module

from equicast_metrics import _logs as _logs  # attaches the NullHandler

if _typing.TYPE_CHECKING:
    from equicast_metrics._annualized_volatility import AnnualizedVolatility
    from equicast_metrics._buy_sell_pressure import BuySellPressure
    from equicast_metrics._cagr import CAGR
    from equicast_metrics._config import CAGR_YEARS, PRESSURE_YEARS, TRADING_DAYS_PER_YEAR
    from equicast_metrics._dividend_frequency import DividendFrequency
    from equicast_metrics._errors import MetricsError, MetricsInputError
    from equicast_metrics._max_drawdown import MaxDrawdown
    from equicast_metrics._models import Metric
    from equicast_metrics._sharpe_ratio import SharpeRatio
    from equicast_metrics._trailing_range import TrailingRange

# Each public name and the module it lives in, imported on first use.
_EXPORTS = {
    "CAGR": "_cagr",
    "CAGR_YEARS": "_config",
    "PRESSURE_YEARS": "_config",
    "TRADING_DAYS_PER_YEAR": "_config",
    "AnnualizedVolatility": "_annualized_volatility",
    "BuySellPressure": "_buy_sell_pressure",
    "DividendFrequency": "_dividend_frequency",
    "MaxDrawdown": "_max_drawdown",
    "Metric": "_models",
    "MetricsError": "_errors",
    "MetricsInputError": "_errors",
    "SharpeRatio": "_sharpe_ratio",
    "TrailingRange": "_trailing_range",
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


def __getattr__(name: str) -> _typing.Any:
    module = _EXPORTS.get(name)
    if module is None:
        raise AttributeError(f"module {__name__!r} has no attribute {name!r}")
    value = getattr(_import_module(f"equicast_metrics.{module}"), name)
    globals()[name] = value
    return value


def __dir__() -> list[str]:
    return sorted([*globals(), *_EXPORTS])
