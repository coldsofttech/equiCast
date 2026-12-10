"""Lists of instruments a user follows without holding them."""

from __future__ import annotations

from typing import TYPE_CHECKING

from equicast._lazy import lazy

if TYPE_CHECKING:
    from equicast.watchlists._quote import WatchlistQuote
    from equicast.watchlists._quotes import watchlist_quotes

__all__ = ["WatchlistQuote", "watchlist_quotes"]

_EXPORTS: dict[str, str | tuple[str, str]] = {
    "WatchlistQuote": "equicast.watchlists._quote",
    "watchlist_quotes": "equicast.watchlists._quotes",
}

__getattr__, __dir__ = lazy(__name__, _EXPORTS, __all__)
