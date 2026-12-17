"""The one job, shared by every user, that keeps the market database up to date."""

from __future__ import annotations

from functools import cache
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from equicast.market import MarketSync, Quote


def _symbols() -> list[str]:
    """Return every symbol any user holds or watches."""
    from equicast_api._sessions import get_equicast

    equicast = get_equicast()
    found: dict[str, None] = {}
    for guid in equicast.guids():
        found.update(dict.fromkeys(equicast.held_symbols(guid)))
        found.update(dict.fromkeys(equicast.watched_symbols(guid)))
    return list(found)


@cache
def get_market_sync() -> MarketSync:
    """Return the market sync, created on first use."""
    from equicast.market import MarketSync, Provider

    from equicast_api._sessions import get_equicast

    equicast = get_equicast()
    return MarketSync.open(
        Provider.YAHOO_FINANCE,
        _symbols,
        equicast.base_currencies,
        equicast.shortest_live_refresh_minutes,
    )


def refresh_minutes() -> int | None:
    """Return how often prices are refreshed, shared by every user, or ``None`` if unknown."""
    import logging

    try:
        return get_market_sync().refresh_minutes
    except Exception:  # noqa: BLE001
        logging.getLogger("equicast_api").warning("cannot read the refresh interval", exc_info=True)
        return None


def stored_quotes(symbols: list[str]) -> dict[str, tuple[Quote, str]]:
    """Return the prices stored in the market database, keyed by the symbol in upper case.

    Nothing is fetched. If the database cannot be read the result is empty, so the caller falls
    back on the live prices.
    """
    import logging

    try:
        return get_market_sync().quotes(symbols)
    except Exception:  # noqa: BLE001
        logging.getLogger("equicast_api").warning("cannot read the market database", exc_info=True)
        return {}


def request_market_sync(symbols: list[str]) -> None:
    """Put symbols first in the sync's line, such as after a holding is added or imported.

    The market data is an extra, so a failure here never fails the request that asked.
    """
    import logging

    try:
        get_market_sync().request(symbols)
    except Exception:  # noqa: BLE001
        logging.getLogger("equicast_api").warning("cannot start the market sync", exc_info=True)


def start_market_sync() -> None:
    """Start the market sync's schedule: it fetches whatever is due now, then every minute."""
    import logging

    try:
        get_market_sync().begin()
    except Exception:  # noqa: BLE001
        logging.getLogger("equicast_api").warning("cannot start the market sync", exc_info=True)


def stop_market_sync(wait: float) -> None:
    """Stop the market sync if it was started, wait for its thread and save its database."""
    if get_market_sync.cache_info().currsize:
        sync = get_market_sync()
        sync.stop(wait=wait)
        sync.checkpoint()
