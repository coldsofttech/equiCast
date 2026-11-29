"""Loads the dividends Yahoo Finance has recorded for an instrument."""

from equicast_market import Dividend, MarketDataError


def load_dividends(symbol: str) -> list[Dividend]:
    """Return every dividend Yahoo Finance has for a symbol, oldest first.

    Raises:
        MarketDataError: If Yahoo Finance cannot be reached or returns unusable data.
    """
    import yfinance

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
