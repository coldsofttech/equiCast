"""Helpers for working on the trailing years of a price history."""

from __future__ import annotations

from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from datetime import date

    from equicast.market import PriceBar


def _years_before(day: date, years: int) -> date:
    try:
        return day.replace(year=day.year - years)
    except ValueError:  # 29 February in a year without one
        return day.replace(year=day.year - years, day=28)


def _trailing_bars(bars: list[PriceBar], years: int) -> list[PriceBar]:
    """Return the bars in the ``years`` before the latest one."""
    if not bars:
        return []
    cutoff = _years_before(bars[-1].day, years)
    return [bar for bar in bars if bar.day > cutoff]


def _daily_returns(bars: list[PriceBar], years: int) -> list[float]:
    """Return the day-to-day change in the close over the trailing ``years``."""
    import itertools

    closes = [bar.close for bar in _trailing_bars(bars, years)]
    return [b / a - 1 for a, b in itertools.pairwise(closes) if a > 0]


def _default_years() -> int:
    from equicast.metrics._config._settings import _DEFAULT_YEARS

    return _DEFAULT_YEARS


def _require_years(years: int) -> None:
    """Raise if ``years`` is not a whole number of years of at least one."""
    if years < 1:
        from equicast.errors._metrics import MetricsInputError

        raise MetricsInputError(f"years must be at least 1, got {years}")
