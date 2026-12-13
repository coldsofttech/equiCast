"""Loads whether an instrument's market is open on Yahoo Finance."""


def _load_market_open(symbol: str) -> bool | None:
    """Return whether the regular trading session is open, or ``None`` if Yahoo does not say.

    Pre-market, after-hours and closed all count as not open.

    Raises:
        MarketDataError: If Yahoo Finance cannot be reached or returns unusable data.
    """
    import yfinance  # type: ignore[import-untyped]

    from equicast.errors import MarketDataError

    try:
        state = (yfinance.Ticker(symbol).info or {}).get("marketState")
    except Exception as exc:
        raise MarketDataError("could not load the market state from Yahoo Finance") from exc
    if not state:
        return None
    return str(state).upper() == "REGULAR"
