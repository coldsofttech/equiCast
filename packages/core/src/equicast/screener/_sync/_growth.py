"""The growth and volatility of a security, from its price history."""

from __future__ import annotations

from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from equicast.market import PriceBar


def _growth_and_volatility(bars: list[PriceBar], years: int) -> tuple[float | None, float | None]:
    """Return the yearly growth rate and the volatility over ``years``, both as fractions."""
    from equicast.metrics import CAGR, AnnualizedVolatility

    return CAGR(years).calculate(bars), AnnualizedVolatility(years).calculate(bars)
