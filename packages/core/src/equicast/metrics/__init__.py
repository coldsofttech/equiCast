"""Growth and risk measures worked out from a price history."""

from __future__ import annotations

from typing import TYPE_CHECKING

from equicast._lazy import lazy
from equicast.metrics import _logs as _logs  # attaches the NullHandler

if TYPE_CHECKING:
    from equicast.metrics._annualized_volatility import AnnualizedVolatility
    from equicast.metrics._buy_sell_pressure import BuySellPressure
    from equicast.metrics._cagr import CAGR
    from equicast.metrics._config import CAGR_YEARS, PRESSURE_YEARS, TRADING_DAYS_PER_YEAR
    from equicast.metrics._dividend_frequency import DividendFrequency
    from equicast.metrics._max_drawdown import MaxDrawdown
    from equicast.metrics._models import Metric
    from equicast.metrics._sharpe_ratio import SharpeRatio
    from equicast.metrics._trailing_range import TrailingRange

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
    "AnnualizedVolatility": "equicast.metrics._annualized_volatility",
    "BuySellPressure": "equicast.metrics._buy_sell_pressure",
    "CAGR": "equicast.metrics._cagr",
    "CAGR_YEARS": "equicast.metrics._config",
    "DividendFrequency": "equicast.metrics._dividend_frequency",
    "MaxDrawdown": "equicast.metrics._max_drawdown",
    "Metric": "equicast.metrics._models",
    "PRESSURE_YEARS": "equicast.metrics._config",
    "SharpeRatio": "equicast.metrics._sharpe_ratio",
    "TRADING_DAYS_PER_YEAR": "equicast.metrics._config",
    "TrailingRange": "equicast.metrics._trailing_range",
}

__getattr__, __dir__ = lazy(__name__, _EXPORTS, __all__)
