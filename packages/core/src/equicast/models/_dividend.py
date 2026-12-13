"""A dividend paid per share, with its value in the user's currency."""

from __future__ import annotations

from dataclasses import dataclass
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from datetime import date


@dataclass(frozen=True)
class DividendPayment:
    """One payment per share on its ex-dividend date.

    ``amount`` is in ``currency``, the currency the security pays in (pounds, not pence).
    ``converted`` is the same amount in the currency asked for, at ``rate``, the exchange rate
    on that day. Both are ``None`` when the currencies cannot be matched.
    """

    date: date
    amount: float
    currency: str | None
    converted: float | None = None
    rate: float | None = None
