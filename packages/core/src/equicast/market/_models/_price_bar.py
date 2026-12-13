"""PriceBar model."""

from __future__ import annotations

from dataclasses import dataclass
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from datetime import date


@dataclass(frozen=True)
class PriceBar:
    """One trading day's prices (open, high, low, close) and traded volume."""

    day: date
    open: float
    high: float
    low: float
    close: float
    volume: float
