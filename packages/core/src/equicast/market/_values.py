"""Coerces loosely typed values from market data vendors."""

from math import isnan
from typing import Any


def _number(value: Any) -> float | None:
    """Return a vendor value as a float, or ``None`` if it is missing or not a number."""
    if isinstance(value, bool) or not isinstance(value, int | float):
        return None
    return float(value) if not isnan(value) else None  # NaN is not a number worth showing


def _text(value: Any) -> str:
    """Return a vendor value as stripped text, or an empty string if it is not text."""
    return value.strip() if isinstance(value, str) else ""
