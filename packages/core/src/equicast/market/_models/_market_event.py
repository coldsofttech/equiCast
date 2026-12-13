"""Corporate events: earnings reports, analyst rating changes and stock splits."""

from __future__ import annotations

from dataclasses import dataclass
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    import datetime


@dataclass(frozen=True)
class EarningsEvent:
    """An earnings report; the figures are missing until the company has reported."""

    date: datetime.date
    eps_estimate: float | None = None
    reported_eps: float | None = None
    surprise_pct: float | None = None


@dataclass(frozen=True)
class RatingEvent:
    """An analyst changing or setting a rating; any of the grades and targets may be missing."""

    date: datetime.date
    firm: str
    action: str = ""
    from_grade: str = ""
    to_grade: str = ""
    price_target_action: str = ""
    prior_price_target: float | None = None
    current_price_target: float | None = None


@dataclass(frozen=True)
class SplitEvent:
    """A stock split; a ratio of 4 is four new shares for one, 0.5 is a reverse split."""

    date: datetime.date
    ratio: float


MarketEvent = EarningsEvent | RatingEvent | SplitEvent
