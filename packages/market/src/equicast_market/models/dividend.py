"""A dividend or distribution paid on one share."""

import datetime
from dataclasses import dataclass


@dataclass(frozen=True)
class Dividend:
    """The amount paid per share, as of its ex-dividend date, in the currency the vendor quotes."""

    date: datetime.date
    amount: float
