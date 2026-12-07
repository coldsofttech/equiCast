"""Compound annual growth."""

from __future__ import annotations

from dataclasses import dataclass
from typing import TYPE_CHECKING

from equicast_metrics.models import Metric

if TYPE_CHECKING:
    from equicast_market import PriceBar


@dataclass(frozen=True)
class CAGR(Metric[list["PriceBar"], float | None]):
    """The compound annual growth rate over the trailing ``years``, as a fraction.

    The start price is the last close on or before the date ``years`` before the latest close.
    Gives ``None`` if the history does not reach back that far or the start price is not positive.
    """

    years: int

    def __post_init__(self) -> None:
        from equicast_metrics.helpers.windows import require_years

        require_years(self.years)

    def calculate(self, data: list[PriceBar]) -> float | None:
        from bisect import bisect_right

        from equicast_metrics.helpers.windows import years_before
        from equicast_metrics.logs import logger

        if not data:
            return None
        cutoff = years_before(data[-1].day, self.years)
        index = bisect_right([bar.day for bar in data], cutoff)
        if index == 0:
            return None
        start = data[index - 1].close
        if start <= 0:
            logger.warning(
                "cagr skipped: non-positive start price %s on %s", start, data[index - 1].day
            )
            return None
        return float((data[-1].close / start) ** (1 / self.years) - 1)
