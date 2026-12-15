"""Tells whether the market still has usable data for a symbol."""

from __future__ import annotations

from typing import TYPE_CHECKING

from equicast._config import _catalog as catalog

if TYPE_CHECKING:
    from collections.abc import Callable, Iterable
    from datetime import date

    from equicast.market import PriceBar

_STALE_DAYS: int = catalog._section("valuation", catalog._MARKET)["stale_days"]
_WORKERS: int = catalog._section("valuation", catalog._MARKET)["max_workers"]


def _is_delisted(history: Callable[[str], list[PriceBar]], symbol: str, today: date) -> bool | None:
    """Return whether a symbol is delisted, or ``None`` when that cannot be told.

    A symbol with no price bars, or whose latest bar is older than the stale limit, is delisted.
    A failed lookup says nothing about the symbol, so it stays unknown rather than flagged.
    """
    from equicast.errors import MarketDataError

    try:
        bars = history(symbol)
    except MarketDataError, ValueError:
        return None
    return _is_stale(bars, today)


def _is_stale(bars: list[PriceBar], today: date) -> bool:
    """Return whether there are no bars, or the latest is older than the stale limit."""
    return not bars or (today - bars[-1].day).days > _STALE_DAYS


def _answers(
    history: Callable[[str], list[PriceBar]], symbols: Iterable[str], today: date
) -> dict[str, bool | None]:
    """Return :func:`_is_delisted` for each distinct symbol, looked up side by side."""
    from concurrent.futures import ThreadPoolExecutor

    wanted = list(dict.fromkeys(symbols))
    with ThreadPoolExecutor(max_workers=max(1, min(_WORKERS, len(wanted)))) as pool:
        found = pool.map(lambda symbol: _is_delisted(history, symbol, today), wanted)
        return dict(zip(wanted, found, strict=True))
