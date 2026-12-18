"""Counts the positions still waiting for a price."""

from __future__ import annotations

from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from collections.abc import Sequence

    from equicast import Holding, Valuation


def unpriced_count(held: Sequence[Holding], values: Sequence[Valuation]) -> int:
    """Return how many values have no price yet, not counting delisted holdings.

    ``values`` lists the direct holdings first, in the order of ``held``, then the pies' positions.
    A delisted holding never gets a price and is valued at cost, so waiting for it would keep a
    page asking again for nothing.
    """
    return sum(
        value.price is None and not (index < len(held) and held[index].delisted)
        for index, value in enumerate(values)
    )
