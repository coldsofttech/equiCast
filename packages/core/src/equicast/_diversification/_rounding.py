"""Round percentages for display so that they still add up."""

from __future__ import annotations

from math import floor


def rounded_percents(percents: list[float], digits: int | None = None) -> list[float]:
    """Round each percentage to ``digits`` places so the rounded values add up to the same total.

    The total is that of ``percents`` rounded to ``digits`` places, 100 for a full split. The
    largest remainders get the extra unit, so no value moves by more than one unit in the last
    place. ``digits`` defaults to the configured number of decimals.
    """
    if digits is None:
        from equicast._config import _catalog as catalog

        digits = int(catalog._section("display", catalog._DIVERSIFICATION)["digits"])
    scale = 10**digits
    scaled = [percent * scale for percent in percents]
    floors = [floor(value) for value in scaled]
    missing = round(sum(scaled)) - sum(floors)
    order = sorted(range(len(scaled)), key=lambda i: (-(scaled[i] - floors[i]), i))
    for i in order[: max(missing, 0)]:
        floors[i] += 1
    return [value / scale for value in floors]
