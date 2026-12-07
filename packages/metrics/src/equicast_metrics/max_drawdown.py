"""The largest drawdown."""

from __future__ import annotations

from dataclasses import dataclass
from typing import TYPE_CHECKING

from equicast_metrics.models import Metric

if TYPE_CHECKING:
    from equicast_market import PriceBar


@dataclass(frozen=True)
class MaxDrawdown(Metric[list["PriceBar"], float | None]):
    """The largest peak-to-trough fall over the trailing ``years``, as a negative fraction."""

    years: int = 1

    def __post_init__(self) -> None:
        from equicast_metrics.helpers.windows import require_years

        require_years(self.years)

    def calculate(self, data: list[PriceBar]) -> float | None:
        from equicast_metrics.helpers.windows import trailing_bars

        window = trailing_bars(data, self.years)
        if not window:
            return None
        peak = 0.0
        worst = 0.0
        for bar in window:
            peak = max(peak, bar.close)
            if peak > 0:
                worst = min(worst, bar.close / peak - 1)
        return worst
