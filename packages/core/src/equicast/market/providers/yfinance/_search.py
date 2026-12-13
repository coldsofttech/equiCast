"""Searches Yahoo Finance for instruments."""

from __future__ import annotations

from typing import TYPE_CHECKING, Any

if TYPE_CHECKING:
    from equicast.market import Instrument


def _website(symbol: str) -> str:
    """Return the company website Yahoo Finance has on record, or an empty string."""
    import yfinance  # type: ignore[import-untyped]

    from equicast.market._families.fund import fund_family_website
    from equicast.market._families.index import index_provider_website

    try:
        info = yfinance.Ticker(symbol).info
        return str(
            info.get("website")
            or fund_family_website(
                info.get("fundFamily") or "",
                info.get("longName") or "",
                info.get("shortName") or "",
            )
            or index_provider_website(info)
        )
    except Exception:
        return ""


def _search_instruments(query: str, limit: int) -> list[Instrument]:
    """Return the instruments Yahoo Finance matches to a ticker or name.

    Raises:
        MarketDataError: If Yahoo Finance cannot be reached or returns unusable data.
    """
    from concurrent.futures import ThreadPoolExecutor

    import yfinance

    from equicast.errors import MarketDataError
    from equicast.market import Instrument
    from equicast.market._settings import _UNSUPPORTED_TYPES

    try:
        quotes: list[dict[str, Any]] = yfinance.Search(
            query, max_results=limit, news_count=0
        ).quotes
    except Exception as exc:
        raise MarketDataError("could not search Yahoo Finance") from exc
    found = [
        quote
        for quote in quotes
        if quote.get("symbol")
        and str(quote.get("quoteType") or "").upper() not in _UNSUPPORTED_TYPES
    ]
    with ThreadPoolExecutor(max_workers=max(1, len(found))) as pool:
        websites = list(pool.map(lambda quote: _website(quote["symbol"]), found))
    return [
        Instrument(
            symbol=quote["symbol"],
            name=quote.get("longname") or quote.get("shortname") or "",
            exchange=quote.get("exchDisp") or quote.get("exchange") or "",
            instrument_type=quote.get("typeDisp") or quote.get("quoteType") or "",
            website=website,
        )
        for quote, website in zip(found, websites, strict=True)
    ]
