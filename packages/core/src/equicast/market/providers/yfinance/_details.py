"""Loads what Yahoo Finance has on record for an instrument."""

from __future__ import annotations

from typing import TYPE_CHECKING, Any

if TYPE_CHECKING:
    from equicast.market import InstrumentDetails


def _load_details(symbol: str) -> InstrumentDetails | None:
    """Return what Yahoo Finance has on record for a symbol, or ``None`` if it has nothing.

    The tax domicile is the country in the ISIN's first two letters.

    Raises:
        MarketDataError: If Yahoo Finance cannot be reached or returns unusable data.
    """
    import yfinance  # type: ignore[import-untyped]

    from equicast.errors import MarketDataError
    from equicast.market import InstrumentDetails
    from equicast.market._families.fund import fund_family_website
    from equicast.market._families.index import index_provider_website
    from equicast.market._settings import _ISIN_LENGTH

    from equicast.market.providers.yfinance._info import _load_info

    try:
        info: dict[str, Any] = _load_info(symbol)
    except Exception as exc:
        raise MarketDataError("could not load the instrument from Yahoo Finance") from exc
    if not info.get("quoteType"):
        return None
    try:
        isin = str(yfinance.Ticker(symbol).isin or "")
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
