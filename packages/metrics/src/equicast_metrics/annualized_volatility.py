"""Annualised volatility."""

from __future__ import annotations

from dataclasses import dataclass
from typing import TYPE_CHECKING

from equicast_metrics.models import Metric

if TYPE_CHECKING:
    from equicast_market import PriceBar


@dataclass(frozen=True)
class AnnualizedVolatility(Metric[list["PriceBar"], float | None]):
    """The annualised standard deviation of daily returns over the trailing ``years``.

    As a fraction (0.245 is 24.5%). Gives ``None`` with fewer than two returns to measure.
    """

    years: int = 1

    def __post_init__(self) -> None:
        from equicast_metrics.helpers.windows import require_years

        require_years(self.years)

    def calculate(self, data: list[PriceBar]) -> float | None:
        import math

        from equicast_metrics.config import TRADING_DAYS_PER_YEAR
        from equicast_metrics.helpers.windows import daily_returns

        returns = daily_returns(data, self.years)
        if len(returns) < 2:
            return None
        mean = sum(returns) / len(returns)
        variance = sum((r - mean) ** 2 for r in returns) / (len(returns) - 1)
        return math.sqrt(variance) * math.sqrt(TRADING_DAYS_PER_YEAR)
