"""Loads the dividends Yahoo Finance has recorded for an instrument."""

from __future__ import annotations

from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from equicast.market import Dividend


def _load_dividends(symbol: str) -> list[Dividend]:
    """Return every dividend Yahoo Finance has for a symbol, oldest first.

    Raises:
        MarketDataError: If Yahoo Finance cannot be reached or returns unusable data.
    """
    import yfinance  # type: ignore[import-untyped]

    from equicast.errors import MarketDataError
    from equicast.market import Dividend

    try:
        payments = yfinance.Ticker(symbol).get_dividends()
        if payments is None:
            return []
        return [
            Dividend(date=stamp.date(), amount=float(amount))
            for stamp, amount in payments.items()
            if amount and float(amount) > 0
        ]
    except Exception as exc:
        raise MarketDataError("could not load the dividends from Yahoo Finance") from exc
