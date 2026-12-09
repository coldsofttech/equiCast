"""The largest drawdown."""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import TYPE_CHECKING

from equicast.metrics._helpers._windows import _default_years
from equicast.metrics._models import Metric

if TYPE_CHECKING:
    from equicast.market import PriceBar


@dataclass(frozen=True)
class MaxDrawdown(Metric[list["PriceBar"], float | None]):
    """The largest peak-to-trough fall over the trailing ``years``, as a negative fraction."""

    years: int = field(default_factory=_default_years)

    def __post_init__(self) -> None:
        from equicast.metrics._helpers._windows import _require_years

        _require_years(self.years)

    def calculate(self, data: list[PriceBar]) -> float | None:
        from equicast.metrics._helpers._windows import _trailing_bars

        window = _trailing_bars(data, self.years)
        if not window:
            return None
        peak = 0.0
        worst = 0.0
        for bar in window:
            peak = max(peak, bar.close)
            if peak > 0:
                worst = min(worst, bar.close / peak - 1)
        return worst
