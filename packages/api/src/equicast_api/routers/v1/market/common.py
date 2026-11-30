"""What the market routes share: errors, the market search dependency and icon links."""

from functools import lru_cache
from typing import Annotated, Any
from urllib.parse import quote

from equicast import MarketSearch, default_db_path
from equicast_market.icons import domain_of
from equicast_market.providers import Provider
from equicast_screener import ScreenerStore, ScreenerSync
from fastapi import Depends, Header, status

from equicast_api.live import LiveQuotes

ICON_ERRORS: dict[int | str, dict[str, Any]] = {
    status.HTTP_404_NOT_FOUND: {"description": "No icon for this website."},
    status.HTTP_422_UNPROCESSABLE_CONTENT: {"description": "Invalid website."},
    status.HTTP_502_BAD_GATEWAY: {"description": "The icon service could not be reached."},
}
SEARCH_ERRORS: dict[int | str, dict[str, Any]] = {
    status.HTTP_422_UNPROCESSABLE_CONTENT: {"description": "Invalid search."},
    status.HTTP_502_BAD_GATEWAY: {"description": "The market data vendor could not be reached."},
}


@lru_cache
def get_screener_store() -> ScreenerStore:
    """Return the Screener's local data, created once per process next to the app's database."""
    return ScreenerStore(default_db_path().parent / "cache" / "screener" / "cache.db")


@lru_cache
def _market_search(provider: Provider) -> MarketSearch:
    return MarketSearch.for_provider(
        provider, default_db_path().parent / "cache" / "market", get_screener_store()
    )


@lru_cache
def get_screener_sync() -> ScreenerSync:
    """Return the job that keeps the Screener's data up to date, created once per process."""
    market = _market_search(Provider.YAHOO_FINANCE)
    return ScreenerSync(
        get_screener_store(),
        market.snapshots,
        website=market.lookup_website,
        history=market.lookup_history,
    )


def get_market_search(
    x_market_provider: Annotated[
        Provider, Header(description="The market data provider the signed-in user chose.")
    ] = Provider.YAHOO_FINANCE,
) -> MarketSearch:
    """Return a search over the market data vendor the request names, cached on disk."""
    return _market_search(x_market_provider)


Market = Annotated[MarketSearch, Depends(get_market_search)]


@lru_cache
def get_live_quotes() -> LiveQuotes:
    """Return the background price refresher, created once per process."""
    return LiveQuotes(lambda provider, symbol: _market_search(Provider(provider)).quote(symbol))


Live = Annotated[LiveQuotes, Depends(get_live_quotes)]
Store = Annotated[ScreenerStore, Depends(get_screener_store)]
Sync = Annotated[ScreenerSync, Depends(get_screener_sync)]


def icon_url(website: str) -> str | None:
    if domain_of(website) is None:
        return None
    return f"/api/v1/market/icon?website={quote(website, safe='')}"
