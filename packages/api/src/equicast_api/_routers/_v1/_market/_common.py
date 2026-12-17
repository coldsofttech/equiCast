"""What the market routes share: errors, the market search dependency and icon links."""

from __future__ import annotations

from functools import cache
from typing import TYPE_CHECKING, Annotated, Any

from equicast import MarketSearch
from equicast.market import Provider
from equicast.screener import Scope, ScreenerStore, ScreenerSync
from fastapi import Depends, Header, HTTPException, status

from equicast_api._live import LiveQuotes
from equicast_api._sessions import CurrentSession, get_equicast

if TYPE_CHECKING:
    import threading

    from equicast import Workspace

ICON_ERRORS: dict[int | str, dict[str, Any]] = {
    status.HTTP_404_NOT_FOUND: {"description": "No icon for this website."},
    status.HTTP_422_UNPROCESSABLE_CONTENT: {"description": "Invalid website."},
    status.HTTP_502_BAD_GATEWAY: {"description": "The icon service could not be reached."},
}
SEARCH_ERRORS: dict[int | str, dict[str, Any]] = {
    status.HTTP_422_UNPROCESSABLE_CONTENT: {"description": "Invalid search."},
    status.HTTP_502_BAD_GATEWAY: {"description": "The market data vendor could not be reached."},
}


def _get_user_guid(session: CurrentSession) -> str:
    """Return the GUID naming the cache folders of the signed-in user."""
    guid = session.profile.guid()
    if guid is None:
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, detail="Sign in to continue.")
    return guid


Guid = Annotated[str, Depends(_get_user_guid)]


@cache
def _workspace(guid: str) -> Workspace:
    from equicast import Workspace

    return Workspace.for_user(guid)


@cache
def _shared_workspace() -> Workspace:
    from equicast import Workspace

    return Workspace.shared()


def _screener_store(guid: str) -> ScreenerStore:
    return _workspace(guid).screener_store()


def _market_search(guid: str, provider: Provider) -> MarketSearch:
    return _workspace(guid).market_search(provider)


_SYNCS: dict[str, ScreenerSync] = {}


@cache
def _syncs_lock() -> threading.Lock:
    import threading

    return threading.Lock()


def screener_sync_for(guid: str) -> ScreenerSync:
    """Return the job that keeps one user's Screener data up to date, created once per user."""
    with _syncs_lock():
        if guid not in _SYNCS:
            market = _market_search(guid, Provider.YAHOO_FINANCE)
            store = _screener_store(guid)
            _SYNCS[guid] = ScreenerSync(
                store,
                market.snapshots,
                website=market.lookup_website,
                fund_facts=market.lookup_fund_facts,
                history=market.lookup_history,
                scope=lambda: _refresh_scope(guid, store),
            )
        return _SYNCS[guid]


def _refresh_scope(guid: str, store: ScreenerStore) -> Scope:
    """Return what a refresh looks up: the user's scope and every symbol they watch or hold.

    The symbols of the built-in Global markets are looked up too.
    """
    from equicast.screener import with_tickers
    from equicast.watchlists import market_symbols

    equicast = get_equicast()
    scope = _current_scope(equicast.screener_scope(guid), store)
    followed = {
        *equicast.watched_symbols(guid),
        *equicast.held_symbols(guid),
        *market_symbols(),
    }
    return with_tickers(scope, sorted(followed))


def _current_scope(saved: Scope | None, store: ScreenerStore) -> Scope:
    """Return the scope a user has: the one they saved, else the one they start with."""
    from equicast.screener import default_scope

    if saved is not None:
        return saved
    regions = {value for value, _ in store.scope_options().fields.get("region", ())}
    return default_scope(regions)


def running_syncs() -> list[ScreenerSync]:
    """Return the refresh jobs created so far, one per user."""
    with _syncs_lock():
        return list(_SYNCS.values())


def forget_user(guid: str) -> None:
    """Stop a deleted user's refresh and live quotes, then delete their market and Screener data."""
    import logging

    from equicast_api._config import SHUTDOWN_WAIT_SECONDS

    with _syncs_lock():
        sync = _SYNCS.pop(guid, None)
    if sync is not None:
        sync.stop(wait=SHUTDOWN_WAIT_SECONDS)
    get_live_quotes().forget(f"{guid}|")
    try:
        _workspace(guid).delete()
    except OSError:
        logging.getLogger(__name__).warning("could not delete the user's cache", exc_info=True)


def _get_screener_store(guid: Guid) -> ScreenerStore:
    """Return the signed-in user's Screener data."""
    return _screener_store(guid)


def _get_screener_sync(guid: Guid) -> ScreenerSync:
    """Return the signed-in user's Screener refresh job."""
    return screener_sync_for(guid)


def _get_market_search(
    guid: Guid,
    x_market_provider: Annotated[
        Provider, Header(description="The market data provider the signed-in user chose.")
    ] = Provider.YAHOO_FINANCE,
) -> MarketSearch:
    """Return a search over the market data vendor the request names, cached on disk."""
    return _market_search(guid, x_market_provider)


Market = Annotated[MarketSearch, Depends(_get_market_search)]


def _get_shared_market(
    x_market_provider: Annotated[
        Provider, Header(description="The market data provider the signed-in user chose.")
    ] = Provider.YAHOO_FINANCE,
) -> MarketSearch:
    """Return a search for what belongs to no user, such as company icons."""
    return _shared_workspace().market_search(x_market_provider)


SharedMarket = Annotated[MarketSearch, Depends(_get_shared_market)]


def live_key(guid: str, provider: Provider) -> str:
    """Return the key a live quote is watched under, so each user's quotes use their own cache."""
    return f"{guid}|{provider.value}"


@cache
def get_live_quotes() -> LiveQuotes:
    """Return the background price refresher, created once per process."""
    from equicast_api._routers._v1._market._batch_quotes import _live_quotes

    return _live_quotes(_market_search)


Live = Annotated[LiveQuotes, Depends(get_live_quotes)]
Store = Annotated[ScreenerStore, Depends(_get_screener_store)]
Sync = Annotated[ScreenerSync, Depends(_get_screener_sync)]


def _get_scope(session: CurrentSession, store: Store) -> Scope:
    """Return the Screener scope of the signed-in user."""
    return _current_scope(session.profile.screener_scope(), store)


CurrentScope = Annotated[Scope, Depends(_get_scope)]


def icon_url(website: str) -> str | None:
    from urllib.parse import quote

    from equicast.market import domain_of

    from equicast_api._routers._v1._paths import API_V1_PREFIX, ICON_ROUTE, MARKET_PREFIX

    if domain_of(website) is None:
        return None
    return f"{API_V1_PREFIX}{MARKET_PREFIX}{ICON_ROUTE}?website={quote(website, safe='')}"
