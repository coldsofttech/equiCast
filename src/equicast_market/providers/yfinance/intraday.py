"""Loads the hourly prices Yahoo Finance has for an instrument."""

from equicast_market import IntradayBar, IntradaySeries, MarketDataError


def load_intraday(symbol: str) -> IntradaySeries:
    """Return the last six months of hourly bars for a symbol, oldest first.

    The series also carries the regular session of the latest day when Yahoo gives it.

    Raises:
        MarketDataError: If Yahoo Finance cannot be reached or returns unusable data.
    """
    import yfinance

    try:
        ticker = yfinance.Ticker(symbol)
        frame = ticker.history(period="6mo", interval="1h", auto_adjust=True)
        frame = frame.dropna(subset=["Close"])
        bars = [
            IntradayBar(
                time=stamp.to_pydatetime(),
                open=float(row["Open"]),
                high=float(row["High"]),
                low=float(row["Low"]),
                close=float(row["Close"]),
                volume=float(row["Volume"]),
            )
            for stamp, row in frame.iterrows()
        ]
        regular = (ticker.history_metadata.get("currentTradingPeriod") or {}).get("regular") or {}
        start = regular.get("start")
        end = regular.get("end")
    except Exception as exc:
        raise MarketDataError("could not load the intraday prices from Yahoo Finance") from exc
    # The session only applies when it is the one the latest bar belongs to, not a later day's.
    if bars and start is not None and end is not None and start <= bars[-1].time < end:
        return IntradaySeries(bars, start.to_pydatetime(), end.to_pydatetime())
    return IntradaySeries(bars)
