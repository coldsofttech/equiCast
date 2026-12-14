"""Ordering and guessing the market symbol of a broker's ticker."""

from __future__ import annotations

from equicast._config import _catalog as catalog

#: The Yahoo suffix of the home exchange for an ISIN's country, for a euro-priced listing.
_EURO_SUFFIX: dict[str, str] = catalog._section("euro_suffix", catalog._TICKERS)
_POUNDS = ("GBp", "GBP")


def _rank(symbol: str, currency: str | None, isin: str | None) -> int:
    """Order ISIN matches: the listing in the row's currency first, then the home exchange."""
    suffix = symbol[symbol.rfind(".") :] if "." in symbol else ""
    if currency in _POUNDS:
        return 0 if suffix == ".L" else 1
    if currency == "EUR":
        home = _EURO_SUFFIX.get((isin or "")[:2].upper())
        return 0 if suffix == home else 1 if suffix in _EURO_SUFFIX.values() else 2
    return 0 if not suffix else 1


def _guess(ticker: str, isin: str | None, currency: str | None) -> str | None:
    """Guess the Yahoo symbol of a broker ticker, or ``None`` when there is no sound guess."""
    if "." in ticker:
        return ticker
    if currency == "USD":
        return ticker
    if currency in _POUNDS:
        return f"{ticker}.L"
    if currency == "EUR":
        suffix = _EURO_SUFFIX.get((isin or "")[:2].upper())
        return f"{ticker}{suffix}" if suffix else None
    return None
