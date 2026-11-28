"""Searches Yahoo Finance for instruments."""

from concurrent.futures import ThreadPoolExecutor
from typing import Any

from equicast_market import Instrument, MarketDataError
from equicast_market.icons import fetch_favicon


def _website(symbol: str) -> str:
    """Return the company website Yahoo Finance has on record, or an empty string."""
    import yfinance

    try:
        return str(yfinance.Ticker(symbol).info.get("website") or "")
    except Exception:
        return ""


class YahooProvider:
    """Market data from Yahoo Finance."""

    def search(self, query: str, limit: int = 10) -> list[Instrument]:
        """Return the instruments Yahoo Finance matches to a ticker or name.

        Raises:
            MarketDataError: If Yahoo Finance cannot be reached or returns unusable data.
        """
        import yfinance

        try:
            quotes: list[dict[str, Any]] = yfinance.Search(
                query, max_results=limit, news_count=0
            ).quotes
        except Exception as exc:
            raise MarketDataError("could not search Yahoo Finance") from exc
        found = [quote for quote in quotes if quote.get("symbol")]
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

    def icon(self, website: str) -> bytes | None:
        """Return the icon for a company website, or ``None`` if there is none.

        Raises:
            MarketDataError: If the icon service cannot be reached.
        """
        return fetch_favicon(website)
