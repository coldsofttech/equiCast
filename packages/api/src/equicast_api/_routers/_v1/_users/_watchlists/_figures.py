"""The figures of a set of symbols, for the user's lists and the built-in ones alike."""

from typing import TYPE_CHECKING

from fastapi import HTTPException, status

if TYPE_CHECKING:
    from collections.abc import Callable
    from typing import Any

    from equicast.screener import ScreenerStore, ScreenerSync
    from equicast.watchlists import WatchlistQuote

    from equicast_api._sessions import CurrentSession


def _figures(
    symbols: list[str],
    added: dict[str, tuple[float, str]],
    session: CurrentSession,
    market: Any,
    store: ScreenerStore,
    sync: ScreenerSync,
    rate_of: Callable[..., Any],
    native: bool = False,
) -> list[WatchlistQuote]:
    """Price the symbols in one request, and start downloading the charts that are missing."""
    from equicast.errors import MarketDataError
    from equicast.watchlists import watchlist_quotes

    try:
        quotes = watchlist_quotes(
            symbols,
            snapshots=market.snapshots,
            rows=store.rows_for(symbols),
            rate_of=rate_of,
            currency=session.profile.currency(),
            added=added,
            native=native,
        )
    except MarketDataError as exc:
        raise HTTPException(status.HTTP_502_BAD_GATEWAY, detail=str(exc)) from exc
    sync.look_up([quote.symbol for quote in quotes if quote.history_pending])
    return quotes
