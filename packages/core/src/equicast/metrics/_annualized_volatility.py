"""Annualised volatility."""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import TYPE_CHECKING

from equicast.metrics._helpers._windows import _default_years
from equicast.metrics._models import Metric

if TYPE_CHECKING:
    from equicast.market import PriceBar


@dataclass(frozen=True)
class AnnualizedVolatility(Metric[list["PriceBar"], float | None]):
    """The annualised standard deviation of daily returns over the trailing ``years``.

    As a fraction (0.245 is 24.5%). Gives ``None`` with fewer than two returns to measure.
    """

    years: int = field(default_factory=_default_years)

    def __post_init__(self) -> None:
        from equicast.metrics._helpers._windows import _require_years

        _require_years(self.years)

    def calculate(self, data: list[PriceBar]) -> float | None:
        import math

        from equicast.metrics._config import TRADING_DAYS_PER_YEAR
        from equicast.metrics._helpers._windows import _daily_returns

        returns = _daily_returns(data, self.years)
        if len(returns) < 2:
            return None
        mean = sum(returns) / len(returns)
        variance = sum((r - mean) ** 2 for r in returns) / (len(returns) - 1)
        return math.sqrt(variance) * math.sqrt(TRADING_DAYS_PER_YEAR)
