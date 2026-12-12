"""Weekly series of several holdings in one currency, over the weeks they share."""

from __future__ import annotations

from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from collections.abc import Sequence

    from equicast.market import PriceBar


def _in_base(bars: Sequence[PriceBar], rates: Sequence[PriceBar]) -> list[PriceBar]:
    """Return ``bars`` converted at the latest rate on or before each day.

    Bars from before the first rate are dropped. Without rates the bars come back unchanged.
    """
    if not rates:
        return list(bars)
    from bisect import bisect_right
    from dataclasses import replace

    ordered = sorted((rate for rate in rates if rate.close > 0), key=lambda rate: rate.day)
    days = [rate.day for rate in ordered]
    converted = []
    for bar in bars:
        at = bisect_right(days, bar.day) - 1
        if at >= 0:
            converted.append(replace(bar, close=bar.close * ordered[at].close))
    return converted


def _common_returns(series: list[list[PriceBar]]) -> tuple[list[PriceBar], list[list[float]]]:
    """Return the shared weeks of weekly ``series`` and each one's returns between them.

    The weeks are given as the first series' bars.
    """
    from itertools import pairwise

    by_week = [{bar.day.isocalendar()[:2]: bar for bar in bars} for bars in series]
    if not by_week:
        return [], []
    weeks = sorted(set(by_week[0]).intersection(*by_week[1:]))
    returns = [
        [bars[later].close / bars[earlier].close - 1 for earlier, later in pairwise(weeks)]
        for bars in by_week
    ]
    return [by_week[0][week] for week in weeks], returns
