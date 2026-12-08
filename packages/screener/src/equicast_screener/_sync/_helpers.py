"""Small functions the refresh is built from."""

from __future__ import annotations

from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from collections.abc import Iterable

    from equicast_market import PriceBar

    from equicast_screener._models import Listing, _Lookup


def _max_threads() -> int:
    """Return the most requests that may run at once: one per processor."""
    import os

    return os.cpu_count() or 1


def _weekly_closes(prices: list[PriceBar], years: int = 1) -> list[float]:
    """Return the last close of each week over ``years`` up to the latest close, oldest first."""
    from datetime import timedelta

    if not prices:
        return []
    cutoff = prices[-1].day - timedelta(days=365 * years)
    weeks: dict[tuple[int, int], float] = {}
    for bar in prices:
        if bar.day >= cutoff:
            year, week, _ = bar.day.isocalendar()
            weeks[(year, week)] = bar.close
    return list(weeks.values())


def _outside_in(due: list[_Lookup], size: int | None = None) -> list[_Lookup]:
    """Reorder lookups, which come largest market cap first, to go from both ends inwards.

    The ``size`` largest come first, then the ``size`` smallest, then the next largest, and so
    on; it is the lookup chunk from the settings when left out. Those of no known size go last.
    """
    if size is None:
        from equicast_screener._sync._settings import LOOKUP_CHUNK

        size = LOOKUP_CHUNK
    sized = [item for item in due if item.sized]
    ordered: list[_Lookup] = []
    low, high = 0, len(sized)
    while low < high:
        ordered += sized[low : low + size]
        low = min(low + size, high)
        take = min(size, high - low)
        ordered += sized[high - take : high]
        high -= take
    return ordered + [item for item in due if not item.sized]


def _all_listings() -> Iterable[Listing]:
    """Return every listing equiCast knows about."""
    from equicast_screener._listings._catalog import _all_listings as catalog

    return catalog()
