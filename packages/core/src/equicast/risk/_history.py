"""Weekly closes of a price history, and how much they move."""

from __future__ import annotations

from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from collections.abc import Sequence

    from equicast.market import PriceBar

_WEEKS_PER_YEAR = 52


def _weekly_bars(bars: list[PriceBar], years: int) -> list[PriceBar]:
    """Return the last usable bar of each week in the ``years`` before the latest one."""
    from equicast.metrics._helpers._windows import _trailing_bars

    usable = sorted((bar for bar in bars if bar.close > 0), key=lambda bar: bar.day)
    weeks = {bar.day.isocalendar()[:2]: bar for bar in _trailing_bars(usable, years)}
    return list(weeks.values())


def _weekly_volatility(weekly: list[PriceBar]) -> float | None:
    """Return the annualised volatility in percent, or ``None`` with under two returns."""
    from itertools import pairwise

    returns = [later.close / earlier.close - 1 for earlier, later in pairwise(weekly)]
    if len(returns) < 2:
        return None
    return _annualised(returns)


def _annualised(returns: Sequence[float]) -> float:
    """Return the yearly volatility in percent of at least two weekly returns."""
    from math import sqrt
    from statistics import stdev

    return stdev(returns) * sqrt(_WEEKS_PER_YEAR) * 100
