"""The trailing price range."""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import TYPE_CHECKING

from equicast_metrics._helpers._windows import _default_years
from equicast_metrics._models import Metric

if TYPE_CHECKING:
    from equicast_market import PriceBar


@dataclass(frozen=True)
class TrailingRange(Metric[list["PriceBar"], tuple[float, float] | None]):
    """The ``(low, high)`` over the trailing ``years``, or ``None`` without bars."""

    years: int = field(default_factory=_default_years)

    def __post_init__(self) -> None:
        from equicast_metrics._helpers._windows import _require_years

        _require_years(self.years)

    def calculate(self, data: list[PriceBar]) -> tuple[float, float] | None:
        from equicast_metrics._helpers._windows import _trailing_bars

        recent = _trailing_bars(data, self.years)
        if not recent:
            return None
        return min(bar.low for bar in recent), max(bar.high for bar in recent)
