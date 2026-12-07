"""A dividend or distribution paid on one share."""

from __future__ import annotations

from dataclasses import dataclass
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    import datetime


@dataclass(frozen=True)
class Dividend:
    """The amount paid per share, as of its ex-dividend date, in the currency the vendor quotes."""

    date: datetime.date
    amount: float
