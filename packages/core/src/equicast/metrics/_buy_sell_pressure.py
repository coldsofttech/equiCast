"""Buy and sell pressure."""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import TYPE_CHECKING

from equicast.metrics._models import Metric

if TYPE_CHECKING:
    from equicast.market import PriceBar


def _pressure_years() -> int:
    from equicast.metrics._config import PRESSURE_YEARS

    return PRESSURE_YEARS


@dataclass(frozen=True)
class BuySellPressure(Metric[list["PriceBar"], tuple[float, float] | None]):
    """The ``(buyers, sellers)`` share of volume pressure over the trailing ``years``.

    A technical proxy for order-flow sentiment (Chaikin money flow), not real order counts. Each
    day's multiplier is where the close sits in that day's range, from +1 at the high to -1 at
    the low, times its volume. Positive flow counts as buying, negative as selling, and each
    side's share of the total is returned as fractions that sum to 1. A day with no range adds
    nothing. Gives ``None`` if there are no bars, no flow either way, or too few of the days in
    the window report any volume (as with some indices).
    """

    years: int = field(default_factory=_pressure_years)

    def __post_init__(self) -> None:
        from equicast.metrics._helpers._windows import _require_years

        _require_years(self.years)

    def calculate(self, data: list[PriceBar]) -> tuple[float, float] | None:
        from equicast.metrics._config._settings import _MIN_VOLUME_SHARE
        from equicast.metrics._helpers._windows import _trailing_bars

        window = _trailing_bars(data, self.years)
        if (
            not window
            or sum(1 for bar in window if bar.volume > 0) < len(window) * _MIN_VOLUME_SHARE
        ):
            return None
        buying = selling = 0.0
        for bar in window:
            if bar.high == bar.low:
                continue
            flow = (
                ((bar.close - bar.low) - (bar.high - bar.close)) / (bar.high - bar.low) * bar.volume
            )
            if flow > 0:
                buying += flow
            else:
                selling -= flow
        total = buying + selling
        if total <= 0:
            return None
        return buying / total, selling / total
