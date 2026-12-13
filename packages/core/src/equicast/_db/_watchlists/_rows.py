"""A watchlist and its items as read from the database."""

from __future__ import annotations

from typing import TYPE_CHECKING, NamedTuple

if TYPE_CHECKING:
    from equicast._db.models import WatchlistItemTable, WatchlistTable


class _WatchlistRow(NamedTuple):
    """A ``watchlists`` row, with the number of items in it."""

    id: int
    name: str
    description: str
    icon: str | None
    position: int
    is_default: bool
    pinned: bool
    created_at: str
    updated_at: str
    item_count: int


class _ItemRow(NamedTuple):
    """A ``watchlist_items`` row."""

    symbol: str
    position: int
    note: str
    added_at: str
    added_price: float | None
    added_currency: str | None


def _row(watchlist: WatchlistTable, item_count: int) -> _WatchlistRow:
    return _WatchlistRow(
        watchlist.id,
        watchlist.name,
        watchlist.description,
        watchlist.icon,
        watchlist.position,
        watchlist.is_default,
        watchlist.pinned,
        watchlist.created_at,
        watchlist.updated_at,
        item_count,
    )


def _item_row(item: WatchlistItemTable) -> _ItemRow:
    return _ItemRow(
        item.symbol,
        item.position,
        item.note,
        item.added_at,
        item.added_price,
        item.added_currency,
    )
