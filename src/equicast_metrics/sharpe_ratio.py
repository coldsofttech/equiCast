"""The Sharpe ratio."""

from __future__ import annotations

from dataclasses import dataclass
from typing import TYPE_CHECKING

from equicast_metrics.models import Metric

if TYPE_CHECKING:
    from equicast_market import PriceBar


@dataclass(frozen=True)
class SharpeRatio(Metric[list["PriceBar"], float | None]):
    """The annualised Sharpe ratio over the trailing ``years``.

    ``risk_free_rate`` is annual. Gives ``None`` with fewer than two returns or no variation.
    """

    years: int = 1
    risk_free_rate: float = 0.0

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
        deviation = math.sqrt(sum((r - mean) ** 2 for r in returns) / (len(returns) - 1))
        if deviation == 0:
            return None
        excess = mean - self.risk_free_rate / TRADING_DAYS_PER_YEAR
        return float(excess / deviation * math.sqrt(TRADING_DAYS_PER_YEAR))
