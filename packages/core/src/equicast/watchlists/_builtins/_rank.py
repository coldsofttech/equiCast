"""Which securities each ranked list takes, and in what order."""

from __future__ import annotations

from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from collections.abc import Iterable, Sequence

    from equicast.screener import ScreenerRow
    from equicast.watchlists._quote import WatchlistQuote

# The weekly closes of a year, and how many a security needs for a year's high to mean something.
_YEAR = 52
_ENOUGH = 4
_PERIODS = {"day": "change_day_pct", "1w": "change_1w_pct", "1m": "change_1m_pct"}
_PERIODS["1y"] = "change_1y_pct"
_WEEKS = {"1w": 1, "1m": 4, "1y": 52}


def _stored_change(row: ScreenerRow, period: str) -> float | None:
    """Return the percent change over a period, from the figures of the last refresh."""
    from equicast.watchlists._quotes import _change

    return _change(row.price, row.trend, _WEEKS[period])


def _pick_movers(rows: Iterable[ScreenerRow], period: str, falling: bool, limit: int) -> list[str]:
    """Return the symbols that rose, or fell, the most over the period."""
    changes = [(_stored_change(row, period), row.symbol) for row in rows]
    moved = [
        (change, symbol)
        for change, symbol in changes
        if change is not None and (change < 0 if falling else change > 0)
    ]
    moved.sort(key=lambda item: item[0], reverse=not falling)
    return [symbol for _, symbol in moved[:limit]]


def _pick_near(rows: Iterable[ScreenerRow], high: bool, percent: float, limit: int) -> list[str]:
    """Return the symbols within ``percent`` of the year's high, or low, closest first."""
    found: list[tuple[float, str]] = []
    for row in rows:
        closes: Sequence[float] = row.trend[-_YEAR:]
        if row.price is None or len(closes) < _ENOUGH:
            continue
        mark = max(*closes, row.price) if high else min(*closes, row.price)
        if mark <= 0:
            continue
        away = abs(row.price - mark) / mark * 100
        if away <= percent:
            found.append((away, row.symbol))
    return [symbol for _, symbol in sorted(found)[:limit]]


def rank_quotes(
    quotes: Iterable[WatchlistQuote], period: str, falling: bool = False
) -> list[WatchlistQuote]:
    """Order quotes by their change over ``day``, ``1w``, ``1m`` or ``1y``; unknown ones last."""
    field = _PERIODS[period]
    sign = 1 if falling else -1

    def key(quote: WatchlistQuote) -> tuple[bool, float]:
        change = getattr(quote, field)
        return change is None, 0.0 if change is None else sign * change

    return sorted(quotes, key=key)
