"""Growth and risk figures calculated from a price history."""

__version__ = "0.1.0"

from equicast_metrics import logs as _logs  # noqa: F401  (attaches the NullHandler)
from equicast_metrics.metrics import (
    CAGR_YEARS,
    PRESSURE_YEARS,
    TRADING_DAYS_PER_YEAR,
    annualized_volatility,
    buy_sell_pressure,
    cagr,
    dividend_frequency,
    max_drawdown,
    sharpe_ratio,
    trailing_range,
)

__all__ = [
    "CAGR_YEARS",
    "PRESSURE_YEARS",
    "TRADING_DAYS_PER_YEAR",
    "annualized_volatility",
    "buy_sell_pressure",
    "cagr",
    "dividend_frequency",
    "max_drawdown",
    "sharpe_ratio",
    "trailing_range",
]
