"""One plain Yahoo Finance search, safe to run many at once.

It is not queued behind other requests (see ``_pacing``), so it backs off by itself.
"""

from __future__ import annotations

from typing import TYPE_CHECKING, Any

if TYPE_CHECKING:
    from equicast.market import Instrument

_TRIES = 3
_DELAY_SECONDS = 1.0


def _quotes(query: str, limit: int) -> list[dict[str, Any]]:
    """Return Yahoo's raw matches, trying again after a pause when it fails or finds nothing.

    Under a burst Yahoo sometimes answers an ISIN it knows with no matches.
    """
    import random
    import time

    import yfinance  # type: ignore[import-untyped]

    from equicast.errors import MarketDataError

    for attempt in range(_TRIES):
        try:
            found: list[dict[str, Any]] = yfinance.Search(
                query, max_results=limit, news_count=0
            ).quotes
            if found or attempt == _TRIES - 1:
                return found
        except Exception as exc:
            if attempt == _TRIES - 1:
                raise MarketDataError("could not search Yahoo Finance") from exc
        time.sleep(_DELAY_SECONDS * 2**attempt * random.uniform(0.5, 1.0))  # noqa: S311
    raise AssertionError("unreachable")  # pragma: no cover


def _search_symbols(query: str, limit: int) -> list[Instrument]:
    """Return the matching instruments without their websites; the type is Yahoo's code.

    Raises:
        MarketDataError: If Yahoo Finance cannot be reached.
    """
    from equicast.market import Instrument
    from equicast.market._settings import _UNSUPPORTED_TYPES

    return [
        Instrument(
            symbol=quote["symbol"],
            name=quote.get("longname") or quote.get("shortname") or "",
            exchange=quote.get("exchDisp") or quote.get("exchange") or "",
            instrument_type=str(quote.get("quoteType") or "").upper(),
        )
        for quote in _quotes(query, limit)
        if quote.get("symbol")
        and str(quote.get("quoteType") or "").upper() not in _UNSUPPORTED_TYPES
    ]
