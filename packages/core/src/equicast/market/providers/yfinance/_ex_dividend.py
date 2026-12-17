"""Loads the ex-dividend date Yahoo Finance has for an instrument."""

from __future__ import annotations

from equicast.market.providers.yfinance._guard import _vendor_call


def _load_ex_dividend(symbol: str) -> str:
    """Return the latest declared ex-dividend date as ``YYYY-MM-DD``, or ``""`` if it has none.

    Raises:
        MarketDataError: If Yahoo Finance cannot be reached or returns unusable data.
    """
    from datetime import UTC, datetime

    import yfinance  # type: ignore[import-untyped]

    with _vendor_call("could not load the ex-dividend date from Yahoo Finance"):
        stamp = (yfinance.Ticker(symbol).info or {}).get("exDividendDate")
        return datetime.fromtimestamp(stamp, UTC).date().isoformat() if stamp else ""
