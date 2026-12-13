"""Loads the ex-dividend date Yahoo Finance has for an instrument."""

from __future__ import annotations


def _load_ex_dividend(symbol: str) -> str:
    """Return the latest declared ex-dividend date as ``YYYY-MM-DD``, or ``""`` if it has none.

    Raises:
        MarketDataError: If Yahoo Finance cannot be reached or returns unusable data.
    """
    from datetime import UTC, datetime

    import yfinance  # type: ignore[import-untyped]

    from equicast.errors import MarketDataError

    try:
        stamp = (yfinance.Ticker(symbol).info or {}).get("exDividendDate")
        return datetime.fromtimestamp(stamp, UTC).date().isoformat() if stamp else ""
    except Exception as exc:
        raise MarketDataError("could not load the ex-dividend date from Yahoo Finance") from exc
