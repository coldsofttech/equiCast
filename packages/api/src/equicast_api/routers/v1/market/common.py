"""What the market routes share: errors, the market search dependency and icon links."""

import threading
from functools import cache
from typing import TYPE_CHECKING, Annotated, Any

from equicast import MarketSearch
from equicast_market.providers import Provider
from equicast_screener import Scope, ScreenerStore, ScreenerSync
from fastapi import Depends, Header, HTTPException, status

from equicast_api.live import LiveQuotes
from equicast_api.routers.v1.ids import UserId
from equicast_api.routers.v1.users.users import Users, get_user_store

if TYPE_CHECKING:
    from pathlib import Path

    from equicast_market import Quote

ICON_ERRORS: dict[int | str, dict[str, Any]] = {
    status.HTTP_404_NOT_FOUND: {"description": "No icon for this website."},
    status.HTTP_422_UNPROCESSABLE_CONTENT: {"description": "Invalid website."},
    status.HTTP_502_BAD_GATEWAY: {"description": "The icon service could not be reached."},
}
SEARCH_ERRORS: dict[int | str, dict[str, Any]] = {
    status.HTTP_422_UNPROCESSABLE_CONTENT: {"description": "Invalid search."},
    status.HTTP_502_BAD_GATEWAY: {"description": "The market data vendor could not be reached."},
}


def user_cache_dir(guid: str) -> Path:
    """Return the folder holding one user's market and Screener data."""
    from equicast import default_db_path

    from equicast_api.config import CACHE_DIR

    return default_db_path().parent / CACHE_DIR / guid


def get_user_guid(user_id: UserId, users: Users) -> str:
    """Return the GUID naming the cache folders of the user in the path."""
    guid = users.guid(user_id)
    if guid is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, detail="no such user")
    return guid


Guid = Annotated[str, Depends(get_user_guid)]


@cache
def _screener_store(guid: str) -> ScreenerStore:
    from equicast_api.config import SCREENER_DB, SCREENER_DIR

    return ScreenerStore(user_cache_dir(guid) / SCREENER_DIR / SCREENER_DB)


@cache
def _market_search(guid: str, provider: Provider) -> MarketSearch:
    from equicast_api.config import MARKET_DIR

    return MarketSearch.for_provider(
        provider, user_cache_dir(guid) / MARKET_DIR, _screener_store(guid)
    )


_SYNCS: dict[str, ScreenerSync] = {}
_SYNCS_LOCK = threading.Lock()


def screener_sync_for(guid: str) -> ScreenerSync:
    """Return the job that keeps one user's Screener data up to date, created once per user."""
    with _SYNCS_LOCK:
        if guid not in _SYNCS:
            market = _market_search(guid, Provider.YAHOO_FINANCE)
            store = _screener_store(guid)
            _SYNCS[guid] = ScreenerSync(
                store,
                market.snapshots,
                website=market.lookup_website,
                fund_facts=market.lookup_fund_facts,
                history=market.lookup_history,
                scope=lambda: current_scope(get_user_store().scope_of_guid(guid), store),
            )
        return _SYNCS[guid]


def current_scope(saved: Scope | None, store: ScreenerStore) -> Scope:
    """Return the scope a user has: the one they saved, else the one they start with."""
    from equicast_screener.scope import default_scope

    return saved if saved is not None else default_scope(store.regions())


def running_syncs() -> list[ScreenerSync]:
    """Return the refresh jobs created so far, one per user."""
    with _SYNCS_LOCK:
        return list(_SYNCS.values())


def forget_user(guid: str) -> None:
    """Stop a deleted user's refresh and live quotes, then delete their market and Screener data."""
    import logging
    import shutil

    from equicast_api.config import SHUTDOWN_WAIT_SECONDS

    with _SYNCS_LOCK:
        sync = _SYNCS.pop(guid, None)
    if sync is not None:
        sync.stop(wait=SHUTDOWN_WAIT_SECONDS)
    get_live_quotes().forget(f"{guid}|")
    try:
        shutil.rmtree(user_cache_dir(guid))
    except FileNotFoundError:
        pass
    except OSError:
        logging.getLogger(__name__).warning("could not delete the user's cache", exc_info=True)


def get_screener_store(guid: Guid) -> ScreenerStore:
    """Return the signed-in user's Screener data."""
    return _screener_store(guid)


def get_screener_sync(guid: Guid) -> ScreenerSync:
    """Return the signed-in user's Screener refresh job."""
    return screener_sync_for(guid)


def get_market_search(
    guid: Guid,
    x_market_provider: Annotated[
        Provider, Header(description="The market data provider the signed-in user chose.")
    ] = Provider.YAHOO_FINANCE,
) -> MarketSearch:
    """Return a search over the market data vendor the request names, cached on disk."""
    return _market_search(guid, x_market_provider)


Market = Annotated[MarketSearch, Depends(get_market_search)]

SHARED_CACHE = "shared"


def get_shared_market(
    x_market_provider: Annotated[
        Provider, Header(description="The market data provider the signed-in user chose.")
    ] = Provider.YAHOO_FINANCE,
) -> MarketSearch:
    """Return a search for what belongs to no user, such as company icons."""
    return _market_search(SHARED_CACHE, x_market_provider)


SharedMarket = Annotated[MarketSearch, Depends(get_shared_market)]


def live_key(guid: str, provider: Provider) -> str:
    """Return the key a live quote is watched under, so each user's quotes use their own cache."""
    return f"{guid}|{provider.value}"


@cache
def get_live_quotes() -> LiveQuotes:
    """Return the background price refresher, created once per process."""

    def fetch(key: str, symbol: str) -> Quote | None:
        guid, provider = key.split("|")
        return _market_search(guid, Provider(provider)).quote(symbol)

    return LiveQuotes(fetch)


Live = Annotated[LiveQuotes, Depends(get_live_quotes)]
Store = Annotated[ScreenerStore, Depends(get_screener_store)]
Sync = Annotated[ScreenerSync, Depends(get_screener_sync)]


def get_scope(user_id: UserId, users: Users, store: Store) -> Scope:
    """Return the Screener scope of the user in the path."""
    return current_scope(users.scope(user_id), store)


CurrentScope = Annotated[Scope, Depends(get_scope)]


def icon_url(website: str) -> str | None:
    from urllib.parse import quote

    from equicast_market.icons import domain_of

    from equicast_api.config import ICON_URL

    if domain_of(website) is None:
        return None
    return ICON_URL.format(website=quote(website, safe=""))
