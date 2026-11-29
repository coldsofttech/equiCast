"""IntradayBar model."""

from dataclasses import dataclass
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
