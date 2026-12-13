"""IntradayBar model."""

from __future__ import annotations

from dataclasses import dataclass
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from datetime import datetime


@dataclass(frozen=True)
class IntradayBar:
    """One hour's prices (open, high, low, close) and traded volume."""

    time: datetime
    open: float
    high: float
    low: float
    close: float
    volume: float
