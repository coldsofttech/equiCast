"""Growth figures calculated from a price history."""

import math
import tomllib
from bisect import bisect_right
from datetime import date
from pathlib import Path

from equicast_market import PriceBar
from equicast_metrics.logs import logger

_METRICS = tomllib.loads((Path(__file__).parent / "metrics.toml").read_text(encoding="utf-8"))[
    "metrics"
]
CAGR_YEARS: tuple[int, ...] = tuple(_METRICS["cagr_years"])
PRESSURE_YEARS: int = _METRICS["pressure_years"]
TRADING_DAYS_PER_YEAR: int = _METRICS["trading_days_per_year"]


def _years_before(day: date, years: int) -> date:
    try:
        return day.replace(year=day.year - years)
    except ValueError:  # 29 February in a year without one
        return day.replace(year=day.year - years, day=28)


def cagr(prices: list[PriceBar], years: int) -> float | None:
    """Return the compound annual growth rate over the trailing ``years``, as a fraction.

    The start price is the last close on or before the date ``years`` before the latest close.
    Returns ``None`` if the history does not reach back that far or the start price is not
    positive.
    """
    if years < 1 or not prices:
        return None
    cutoff = _years_before(prices[-1].day, years)
    index = bisect_right([bar.day for bar in prices], cutoff)
    if index == 0:
        return None
    start = prices[index - 1].close
    if start <= 0:
        logger.warning("cagr skipped: non-positive start price %s on %s", start, prices[index - 1].day)
        return None
    return float((prices[-1].close / start) ** (1 / years) - 1)


def buy_sell_pressure(
    bars: list[PriceBar], years: int = PRESSURE_YEARS
) -> tuple[float, float] | None:
    """Return the ``(buyers, sellers)`` share of volume pressure over the trailing ``years``.

    A technical proxy for order-flow sentiment (Chaikin money flow), not real order counts. Each
    day's multiplier is where the close sits in that day's range, from +1 at the high to -1 at
    the low, times its volume. Positive flow counts as buying, negative as selling, and each
    side's share of the total is returned as fractions that sum to 1. A day with no range adds
    nothing. Returns ``None`` if there are no bars, no flow either way, or fewer than half of the
    days in the window report any volume (as with some indices).
    """
    if not bars:
        return None
    cutoff = _years_before(bars[-1].day, years)
    window = [bar for bar in bars if bar.day > cutoff]
    if not window or sum(1 for bar in window if bar.volume > 0) < len(window) / 2:
        return None
    buying = selling = 0.0
    for bar in window:
        if bar.high == bar.low:
            continue
        flow = ((bar.close - bar.low) - (bar.high - bar.close)) / (bar.high - bar.low) * bar.volume
        if flow > 0:
            buying += flow
        else:
            selling -= flow
    total = buying + selling
    if total <= 0:
        return None
    return buying / total, selling / total


def annualized_volatility(bars: list[PriceBar], years: int = 1) -> float | None:
    """Return the annualised standard deviation of daily returns over the trailing ``years``.

    As a fraction (0.245 is 24.5%). Returns ``None`` with fewer than two returns to measure.
    """
    if not bars:
        return None
    cutoff = _years_before(bars[-1].day, years)
    closes = [bar.close for bar in bars if bar.day > cutoff]
    returns = [b / a - 1 for a, b in zip(closes, closes[1:], strict=False) if a > 0]
    if len(returns) < 2:
        return None
    mean = sum(returns) / len(returns)
    variance = sum((r - mean) ** 2 for r in returns) / (len(returns) - 1)
    return math.sqrt(variance) * math.sqrt(TRADING_DAYS_PER_YEAR)


def dividend_frequency(payments_last_year: int) -> str | None:
    """Name how often a dividend is paid from the number of payments in the last year."""
    if payments_last_year >= 10:
        return "Monthly"
    if payments_last_year >= 3:
        return "Quarterly"
    if payments_last_year == 2:
        return "Semi-annual"
    if payments_last_year == 1:
        return "Annual"
    return None


def trailing_range(bars: list[PriceBar], years: int = 1) -> tuple[float, float] | None:
    """Return the ``(low, high)`` over the trailing ``years``, or ``None`` without bars."""
    if not bars:
        return None
    cutoff = _years_before(bars[-1].day, years)
    recent = [bar for bar in bars if bar.day > cutoff]
    if not recent:
        return None
    return min(bar.low for bar in recent), max(bar.high for bar in recent)


def sharpe_ratio(bars: list[PriceBar], years: int = 1, risk_free_rate: float = 0.0) -> float | None:
    """Return the annualised Sharpe ratio over the trailing ``years``.

    ``risk_free_rate`` is annual. Returns ``None`` with fewer than two returns or no variation.
    """
    if not bars:
        return None
    cutoff = _years_before(bars[-1].day, years)
    closes = [bar.close for bar in bars if bar.day > cutoff]
    returns = [b / a - 1 for a, b in zip(closes, closes[1:], strict=False) if a > 0]
    if len(returns) < 2:
        return None
    mean = sum(returns) / len(returns)
    deviation = math.sqrt(sum((r - mean) ** 2 for r in returns) / (len(returns) - 1))
    if deviation == 0:
        return None
    excess = mean - risk_free_rate / TRADING_DAYS_PER_YEAR
    return float(excess / deviation * math.sqrt(TRADING_DAYS_PER_YEAR))


def max_drawdown(bars: list[PriceBar], years: int = 1) -> float | None:
    """Return the largest peak-to-trough fall over the trailing ``years``, as a negative fraction."""
    if not bars:
        return None
    cutoff = _years_before(bars[-1].day, years)
    peak = 0.0
    worst = 0.0
    seen = False
    for bar in bars:
        if bar.day <= cutoff:
            continue
        seen = True
        peak = max(peak, bar.close)
        if peak > 0:
            worst = min(worst, bar.close / peak - 1)
    return worst if seen else None
