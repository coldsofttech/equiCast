"""A pie's steps priced from the stored market data, for its value history, and its reader."""

from __future__ import annotations

from datetime import date, timedelta
from typing import TYPE_CHECKING, Annotated

from equicast import PieHistory
from fastapi import Depends

from equicast_api._routers._v1._users._accounts._stored_pricing import _stored_priced
from equicast_api._routers._v1._users._errors import account_errors
from equicast_api._routers._v1._users._stores import cached_store, store_dependency

if TYPE_CHECKING:
    from equicast import Valuer
    from equicast.pies import Point


_history_at = cached_store(PieHistory)
_get_pie_history = store_dependency(_history_at)


Histories = Annotated[PieHistory, Depends(_get_pie_history)]


def _points(
    histories: PieHistory,
    valued: Valuer,
    ids: tuple[int, int, int],
    interval: str | None,
) -> tuple[list[Point], int]:
    """Return the value series from the stored prices, and how many symbols had none yet."""
    from equicast.imports import OPENING_DATE
    from equicast.pies import build_value_series, first_trade_date

    with account_errors():
        steps = histories.steps(*ids)
    fallback = (date.today() - timedelta(days=365)).isoformat()
    start = first_trade_date(steps, OPENING_DATE) or fallback
    priced, unpriced = _stored_priced(valued, steps, interval)
    return build_value_series(steps, priced, start), unpriced
