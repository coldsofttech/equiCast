"""Maps database rows to the watchlist models."""

from __future__ import annotations

from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from equicast._db._watchlists._rows import _ItemRow, _WatchlistRow
    from equicast.models import Watchlist, WatchlistItem


def _watchlist_from_row(row: _WatchlistRow) -> Watchlist:
    from equicast.models import Watchlist

    return Watchlist(**row._asdict())


def _item_from_row(row: _ItemRow) -> WatchlistItem:
    from equicast.models import WatchlistItem

    return WatchlistItem(**row._asdict())
