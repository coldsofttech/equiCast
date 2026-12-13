"""The watchlist models."""

from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class Watchlist:
    """A named list of instruments a user follows."""

    id: int
    name: str
    description: str
    icon: str | None
    position: int
    is_default: bool
    pinned: bool
    created_at: str
    updated_at: str
    item_count: int = 0


@dataclass(frozen=True)
class WatchlistItem:
    """An instrument in a watchlist, with the price it had when it was added, if known."""

    symbol: str
    position: int
    note: str
    added_at: str
    added_price: float | None = None
    added_currency: str | None = None
