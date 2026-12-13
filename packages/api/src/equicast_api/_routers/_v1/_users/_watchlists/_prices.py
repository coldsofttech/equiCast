"""The price a symbol has when it is added to a watchlist."""

from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from collections.abc import Callable

    from equicast.market import MarketSearch


def _added_prices(
    market: MarketSearch, symbols: list[str]
) -> Callable[[str], tuple[float, str] | None]:
    """Fetch the prices of these symbols in one request and look them up by symbol.

    Adding never fails for want of a price: an unreachable vendor leaves them unknown.
    """
    from equicast.errors import MarketDataError

    wanted = [symbol.strip().upper() for symbol in symbols if symbol.strip()]
    try:
        found = {item.symbol.upper(): item for item in market.snapshots(wanted)} if wanted else {}
    except MarketDataError:
        found = {}

    def price_of(symbol: str) -> tuple[float, str] | None:
        item = found.get(symbol)
        if item is None or item.price is None:
            return None
        return item.price, item.currency

    return price_of
