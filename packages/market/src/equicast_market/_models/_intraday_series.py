"""IntradaySeries model."""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from datetime import datetime

    from equicast_market._models._intraday_bar import IntradayBar


@dataclass(frozen=True)
class IntradaySeries:
    """Hourly bars and the regular trading session of the latest day they cover, if known."""

    bars: list[IntradayBar] = field(default_factory=list)
    session_start: datetime | None = None
    session_end: datetime | None = None
