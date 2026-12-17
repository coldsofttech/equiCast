"""Lists of instruments a user follows without holding them."""

from __future__ import annotations

from typing import TYPE_CHECKING

from equicast._lazy import lazy

if TYPE_CHECKING:
    from equicast._addons._loader import ex_dividends_soon
    from equicast.watchlists._builtins._rank import rank_quotes
    from equicast.watchlists._builtins._select import screener_picks
    from equicast.watchlists._builtins._settings import builtin_limit, market_symbols
    from equicast.watchlists._held import HeldInstrument
    from equicast.watchlists._quote import WatchlistQuote
    from equicast.watchlists._quotes import watchlist_quotes

__all__ = [
    "HeldInstrument",
    "WatchlistQuote",
    "builtin_limit",
    "ex_dividends_soon",
    "market_symbols",
    "rank_quotes",
    "screener_picks",
    "watchlist_quotes",
]

_EXPORTS: dict[str, str | tuple[str, str]] = {
    "HeldInstrument": "equicast.watchlists._held",
    "WatchlistQuote": "equicast.watchlists._quote",
    "ex_dividends_soon": "equicast._addons._loader",
    "market_symbols": "equicast.watchlists._builtins._settings",
    "builtin_limit": "equicast.watchlists._builtins._settings",
    "rank_quotes": "equicast.watchlists._builtins._rank",
    "screener_picks": "equicast.watchlists._builtins._select",
    "watchlist_quotes": "equicast.watchlists._quotes",
}

__getattr__, __dir__ = lazy(__name__, _EXPORTS, __all__)
