"""The value series the account and pie history routes return."""

from __future__ import annotations

from typing import TYPE_CHECKING, TypedDict

if TYPE_CHECKING:
    from collections.abc import Sequence

    from equicast.pies import Point


class SeriesFields(TypedDict):
    """The columns shared by the account and pie history responses."""

    open: list[float]
    high: list[float]
    low: list[float]
    close: list[float]
    invested: list[float]


def series_fields(points: Sequence[Point]) -> SeriesFields:
    """Return the worth and cost columns of ``points``.

    A worth has no open, high or low of its own, so all four columns hold the same values.
    """
    values = [p.value for p in points]
    return {
        "open": values,
        "high": values,
        "low": values,
        "close": values,
        "invested": [p.invested for p in points],
    }
