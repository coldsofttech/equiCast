"""Loads the latest price Yahoo Finance has for an instrument."""

from equicast_market import MarketDataError, Quote


def load_quote(symbol: str) -> Quote | None:
    """Return the latest price, or ``None`` if Yahoo Finance has none.

    Raises:
        MarketDataError: If Yahoo Finance cannot be reached or returns unusable data.
    """
    import yfinance

    try:
        ticker = yfinance.Ticker(symbol)
        info = ticker.info or {}
        price = info.get("currentPrice") or info.get("regularMarketPrice")
        previous = info.get("regularMarketPreviousClose")
        currency = info.get("currency") or ""
        if price is None:
            price = ticker.fast_info.last_price
            previous = ticker.fast_info.previous_close
            currency = ticker.fast_info.currency or currency
    except Exception as exc:
        raise MarketDataError("could not load the price from Yahoo Finance") from exc
    if not isinstance(price, int | float) or price != price:
        return None
    previous_close = previous if isinstance(previous, int | float) and previous == previous else None
    return Quote(price=float(price), previous_close=previous_close, currency=str(currency))
