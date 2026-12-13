"""Pricing a pie's steps for its value history, and the reader of that history."""

from __future__ import annotations

from datetime import UTC, date, timedelta
from functools import lru_cache
from typing import TYPE_CHECKING, Annotated

from equicast import PieHistory
from fastapi import Depends, HTTPException, status

from equicast_api._sessions import Equi

if TYPE_CHECKING:
    from pathlib import Path

    from equicast import MarketSearch, Valuer
    from equicast.pies import Point, Priced, Step


@lru_cache
def _history_at(path: Path) -> PieHistory:
    return PieHistory(path)


def _get_pie_history(equicast: Equi) -> PieHistory:
    """Return the pie history reader for the equiCast database in use."""
    return _history_at(equicast.path)


Histories = Annotated[PieHistory, Depends(_get_pie_history)]


def _priced(
    market: MarketSearch, valued: Valuer, steps: dict[str, list[Step]], interval: str | None
) -> dict[str, Priced]:
    """Fetch every symbol's prices and the exchange rates they need, skipping what is unknown."""
    from equicast.errors import MarketDataError
    from equicast.imports import split_currency
    from equicast.pies import Priced

    valued.warm(steps)
    rates: dict[str, tuple[list[str], list[float]]] = {}

    def rate_series(major: str) -> tuple[list[str], list[float]] | None:
        if major == valued.currency:
            return [], []
        if major not in rates:
            try:
                bars = market.history(f"{major}{valued.currency}=X")
            except MarketDataError, ValueError:
                bars = []
            rates[major] = ([b.day.isoformat() for b in bars], [b.close for b in bars])
        return rates[major] if rates[major][0] else None

    found: dict[str, Priced] = {}
    for symbol in steps:
        quoted = valued.quoted_currency(symbol)
        if quoted is None:
            continue
        major, divisor = split_currency(quoted)
        rate = rate_series(major)
        if rate is None:
            continue
        try:
            if interval is None:
                bars = market.history(symbol)
                keys = [b.day.isoformat() for b in bars]
                closes = [b.close for b in bars]
            else:
                series = market.intraday(symbol, interval).bars
                keys = [b.time.astimezone(UTC).isoformat() for b in series]
                closes = [b.close for b in series]
        except MarketDataError, ValueError:
            continue
        if keys:
            found[symbol] = Priced(keys, [close / divisor for close in closes], *rate)
    return found


def _points(
    histories: PieHistory,
    market: MarketSearch,
    valued: Valuer,
    ids: tuple[int, int, int],
    interval: str | None,
) -> list[Point]:
    from equicast import NotFoundError
    from equicast.errors import MarketDataError
    from equicast.imports import OPENING_DATE
    from equicast.pies import build_value_series, first_trade_date

    try:
        steps = histories.steps(*ids)
        fallback = (date.today() - timedelta(days=365)).isoformat()
        start = first_trade_date(steps, OPENING_DATE) or fallback
        return build_value_series(steps, _priced(market, valued, steps, interval), start)
    except NotFoundError as exc:
        raise HTTPException(status.HTTP_404_NOT_FOUND, detail=str(exc)) from exc
    except MarketDataError as exc:
        raise HTTPException(status.HTTP_502_BAD_GATEWAY, detail=str(exc)) from exc
