"""Exact decimal values for the arithmetic of import plans."""

from __future__ import annotations

from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from decimal import Decimal


def _dec(value: float | int | str) -> Decimal:
    """Return ``value`` as the decimal it was written as, not as its binary float expansion."""
    from decimal import Decimal

    return Decimal(repr(value)) if isinstance(value, float) else Decimal(value)
