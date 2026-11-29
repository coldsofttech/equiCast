"""Loads what Yahoo Finance has on record for an instrument."""

from typing import Any

from equicast_market import InstrumentDetails, MarketDataError
from equicast_market.families.fund import fund_family_website
from equicast_market.families.index import index_provider_website

_ISIN_LENGTH = 12


def load_details(symbol: str) -> InstrumentDetails | None:
    """Return what Yahoo Finance has on record for a symbol, or ``None`` if it has nothing.

    The tax domicile is the country in the ISIN's first two letters.

    Raises:
        MarketDataError: If Yahoo Finance cannot be reached or returns unusable data.
    """
    import yfinance

    try:
        ticker = yfinance.Ticker(symbol)
        info: dict[str, Any] = ticker.info or {}
    except Exception as exc:
        raise MarketDataError("could not load the instrument from Yahoo Finance") from exc
    if not info.get("quoteType"):
        return None
    try:
        isin = str(ticker.isin or "")
    except Exception:
        isin = ""
    isin = isin if len(isin) == _ISIN_LENGTH and isin[:2].isalpha() else ""
    return InstrumentDetails(
        symbol=symbol,
        name=info.get("longName") or info.get("shortName") or "",
        exchange=info.get("exchange") or "",
        quote_type=info.get("quoteType") or "",
        isin=isin,
        tax_domicile=isin[:2],
        website=info.get("website")
        or fund_family_website(
            info.get("fundFamily") or "", info.get("longName") or "", info.get("shortName") or ""
        )
        or index_provider_website(info),
    )
