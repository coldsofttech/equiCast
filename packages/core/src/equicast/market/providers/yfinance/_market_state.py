"""Loads whether an instrument's market is open on Yahoo Finance."""

from equicast.market.providers.yfinance._guard import _vendor_call


def _load_market_open(symbol: str) -> bool | None:
    """Return whether the regular trading session is open, or ``None`` if Yahoo does not say.

    Pre-market, after-hours and closed all count as not open.

    Raises:
        MarketDataError: If Yahoo Finance cannot be reached or returns unusable data.
    """
    import yfinance  # type: ignore[import-untyped]

    with _vendor_call("could not load the market state from Yahoo Finance"):
        state = (yfinance.Ticker(symbol).info or {}).get("marketState")
    if not state:
        return None
    return str(state).upper() == "REGULAR"
