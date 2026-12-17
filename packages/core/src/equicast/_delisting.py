"""Tells whether the market still has usable data for a symbol."""

from __future__ import annotations

from typing import TYPE_CHECKING

from equicast._config import _catalog as catalog

if TYPE_CHECKING:
    from collections.abc import Callable, Iterable
    from datetime import date

    from equicast._db import HoldingRow
    from equicast.market import PriceBar, Snapshot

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


_BATCH = 100  # symbols per batched quote


def _live(
    snapshots: Callable[[list[str]], list[Snapshot]], symbols: Iterable[str], today: date
) -> set[str]:
    """Return the upper-case symbols with a price that traded within the stale limit, so they need
    no history lookup.

    A symbol the vendor leaves out, prices at nothing, gives no trade time or last traded longer ago
    than the stale limit is not returned; it is checked the slow way. A failed batch says nothing
    about its symbols, so they are checked that way too.
    """
    import logging
    from datetime import date as _date

    wanted = list(dict.fromkeys(s.upper() for s in symbols))
    live: set[str] = set()
    for start in range(0, len(wanted), _BATCH):
        try:
            found = snapshots(wanted[start : start + _BATCH])
        except Exception:
            logging.getLogger(__name__).warning("could not price a batch of symbols", exc_info=True)
            continue
        for snap in found:
            if not (snap.price and snap.price > 0 and snap.price_time):
                continue
            if (today - _date.fromtimestamp(snap.price_time)).days <= _STALE_DAYS:
                live.add(snap.symbol.upper())
    return live


def _due(rows: Iterable[HoldingRow], today: date, unpriced: Iterable[str]) -> list[HoldingRow]:
    """Return the holdings still to check: never checked, flagged, or named in ``unpriced``."""
    extra = {t.upper() for t in unpriced}
    return [
        row
        for row in rows
        if row.delisted_checked != today.isoformat()
        and (not row.delisted_checked or row.delisted or row.ticker.upper() in extra)
    ]


def _answers(
    history: Callable[[str], list[PriceBar]],
    symbols: Iterable[str],
    today: date,
    priced: Iterable[str] = (),
) -> dict[str, bool | None]:
    """Return :func:`_is_delisted` for each distinct symbol, looked up side by side.

    A symbol in ``priced`` has a live price, so it is not delisted and needs no history lookup.
    """
    from concurrent.futures import ThreadPoolExecutor

    live = {symbol.upper() for symbol in priced}
    distinct = list(dict.fromkeys(symbols))
    wanted = [s for s in distinct if s.upper() not in live]
    with ThreadPoolExecutor(max_workers=max(1, min(_WORKERS, len(wanted)))) as pool:
        found = pool.map(lambda symbol: _is_delisted(history, symbol, today), wanted)
        answers = dict(zip(wanted, found, strict=True))
    return {symbol: answers.get(symbol, False) for symbol in distinct}
