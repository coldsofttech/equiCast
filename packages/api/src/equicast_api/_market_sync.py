"""The one job, shared by every user, that keeps the market database up to date."""

from __future__ import annotations

from functools import cache
from typing import TYPE_CHECKING, Any

if TYPE_CHECKING:
    from collections.abc import Callable

    from equicast.market import FundHoldings, IntradaySeries, MarketSync, Quote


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


_READ_FAILED = "cannot read the market database"


def _safe[T](call: Callable[[MarketSync], Any], default: T, message: str) -> T:
    """Run ``call`` on the market sync, and log a failure instead of raising it.

    The market data is an extra, so a failure gives ``default`` and never fails the request.
    """
    import logging

    try:
        result: T = call(get_market_sync())
        return result
    except Exception:
        logging.getLogger("equicast_api").warning(message, exc_info=True)
        return default


def refresh_minutes() -> int | None:
    """Return how often prices are refreshed, shared by every user, or ``None`` if unknown."""
    return _safe(lambda sync: sync.refresh_minutes, None, "cannot read the refresh interval")


def stored_quotes(symbols: list[str]) -> dict[str, tuple[Quote, str]]:
    """Return the prices stored in the market database, keyed by the symbol in upper case.

    Nothing is fetched. If the database cannot be read the result is empty, so the caller falls
    back on the live prices.
    """
    return _safe(lambda sync: sync.quotes(symbols), {}, _READ_FAILED)


def stored_closes(
    symbols: list[str], interval: str | None = None
) -> dict[str, tuple[list[str], list[float]]]:
    """Return the closes stored in the market database as ``(keys, closes)``, by upper-case symbol.

    The keys are ISO dates, or ISO times for an intraday ``interval``. Nothing is fetched: a symbol
    with no bars is queued for the background sync, and left out. If the database cannot be read
    the result is empty.
    """
    return _safe(lambda sync: sync.closes(symbols, interval), {}, _READ_FAILED)


def history_pending(symbols: list[str]) -> set[str]:
    """Return the symbols, in upper case, whose full daily history is still downloading."""
    return _safe(lambda sync: sync.history_pending(symbols), set(), _READ_FAILED)


def stored_intraday(symbol: str, interval: str = "1h") -> IntradaySeries | None:
    """Return the intraday bars and trading session stored in the market database, oldest first.

    Nothing is fetched: a symbol with no bars is queued for the background sync and gives ``None``,
    as does a database that cannot be read, so the caller can fall back on the vendor.
    """
    return _safe(lambda sync: sync.intraday(symbol, interval), None, _READ_FAILED)


def stored_news_image(url: str) -> tuple[bytes, str] | None:
    """Return a news thumbnail kept in the market database and its content type, or ``None``.

    Nothing is fetched. If the database cannot be read the result is ``None``, so the caller asks
    the site.
    """
    return _safe(lambda sync: sync.news_image(url), None, _READ_FAILED)


def keep_news_image(url: str, image: bytes, content_type: str) -> None:
    """Keep a thumbnail just fetched from its site, so it is not fetched again.

    The market data is an extra, so a failure here never fails the request that asked.
    """
    return _safe(
        lambda sync: sync.keep_news_image(url, image, content_type),
        None,
        "cannot keep the news image",
    )


def stored_cagr(symbol: str) -> dict[int, float | None] | None:
    """Return the growth worked out from the bars in the market database, by trailing years.

    Nothing is fetched: a symbol with no bars is queued for the background sync and gives ``None``,
    as does a database that cannot be read, so the caller can ask again shortly.
    """
    return _safe(lambda sync: sync.cagr(symbol), None, _READ_FAILED)


def stored_instruments(symbols: list[str]) -> dict[str, tuple[str, str]]:
    """Return the ``(quote_type, name)`` stored in the market database, by upper-case symbol.

    Nothing is fetched: a symbol with no stored instrument is queued for the background sync, and
    left out. If the database cannot be read the result is empty.
    """
    return _safe(lambda sync: sync.instruments(symbols), {}, _READ_FAILED)


def stored_fund_categories(symbols: list[str]) -> dict[str, str]:
    """Return the fund categories stored in the market database, by upper-case symbol.

    Nothing is fetched: a fund whose facts are not stored yet is queued for the background sync,
    and left out. If the database cannot be read the result is empty.
    """
    return _safe(lambda sync: sync.fund_categories(symbols), {}, _READ_FAILED)


def stored_profiles(symbols: list[str]) -> dict[str, tuple[str, str]]:
    """Return the ``(sector, industry)`` stored in the market database, by upper-case symbol.

    Nothing is fetched: a symbol with no stored profile is queued for the background sync, and
    left out. If the database cannot be read the result is empty.
    """
    return _stored("profiles", symbols, {})


def stored_market_caps(symbols: list[str]) -> dict[str, float | None]:
    """Return the market caps (net assets for a fund) stored, by upper-case symbol.

    Nothing is fetched: a symbol whose figure is not stored yet is queued for the background
    sync, and left out. If the database cannot be read the result is empty.
    """
    return _stored("market_caps", symbols, {})


def stored_fund_holdings(symbols: list[str]) -> dict[str, FundHoldings | None]:
    """Return what each fund holds, by upper-case symbol; ``None`` if the vendor has no figures.

    Nothing is fetched: a fund that is not stored yet is queued for the background sync, and
    left out. If the database cannot be read the result is empty.
    """
    return _stored("fund_holdings", symbols, {})


def _stored(reader: str, symbols: list[str], empty: dict[str, Any]) -> dict[str, Any]:
    if not symbols:
        return empty
    return _safe(lambda sync: getattr(sync, reader)(symbols), empty, _READ_FAILED)


def request_market_sync(symbols: list[str]) -> None:
    """Put symbols first in the sync's line, such as after a holding is added or imported.

    The market data is an extra, so a failure here never fails the request that asked.
    """
    return _safe(lambda sync: sync.request(symbols), None, "cannot start the market sync")


def start_market_sync() -> None:
    """Start the market sync's schedule: it fetches whatever is due now, then every minute."""
    return _safe(lambda sync: sync.begin(), None, "cannot start the market sync")


def stop_market_sync(wait: float) -> None:
    """Stop the market sync if it was started, wait for its thread and save its database."""
    if get_market_sync.cache_info().currsize:
        sync = get_market_sync()
        sync.stop(wait=wait)
        sync.checkpoint()
