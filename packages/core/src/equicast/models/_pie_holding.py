"""The pie holding model."""

from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class PieHolding:
    """A symbol in a pie, with its target allocation and how far its actual weight has drifted.

    ``value``, ``actual_pct`` and ``drift_pct`` are ``None`` when the holding has a quantity but
    no price is known; it is then left out of the pie's total value.
    """

    id: int
    pie_id: int
    symbol: str
    target_pct: float
    quantity: float = 0.0
    average_price: float = 0.0
    price: float | None = None
    value: float | None = None
    actual_pct: float | None = None
    drift_pct: float | None = None
