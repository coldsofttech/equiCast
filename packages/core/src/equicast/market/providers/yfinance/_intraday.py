"""Loads the hourly and five-minute prices Yahoo Finance has for an instrument."""

from __future__ import annotations

from typing import TYPE_CHECKING

from equicast.market.providers.yfinance._guard import _vendor_call

if TYPE_CHECKING:
    from equicast.market import IntradaySeries


def _load_intraday(symbol: str, interval: str = "1h") -> IntradaySeries:
    """Return the bars of the given size for a symbol, oldest first.

    ``1h`` covers the last six months and ``5m`` the last 60 days, pre- and post-market included.
    The series also carries the regular session of the latest day when Yahoo gives it.

    Raises:
        MarketDataError: If the interval is unsupported, or Yahoo Finance cannot be reached or
            returns unusable data.
    """
    import yfinance  # type: ignore[import-untyped]

    from equicast.errors import MarketDataError
    from equicast.market import IntradayBar, IntradaySeries
    from equicast.market._settings import _INTRADAY_PERIODS

    if interval not in _INTRADAY_PERIODS:
        raise MarketDataError(f"unsupported intraday interval: {interval}")
    with _vendor_call("could not load the intraday prices from Yahoo Finance"):
        ticker = yfinance.Ticker(symbol)
        frame = ticker.history(
            period=_INTRADAY_PERIODS[interval], interval=interval, auto_adjust=True, prepost=True
        )
        frame = frame.dropna(subset=["Close"])
        rows = frame[["Open", "High", "Low", "Close", "Volume"]].to_numpy(dtype=float).tolist()
        bars = [
            IntradayBar(time=stamp, open=o, high=h, low=lo, close=c, volume=v)
            for stamp, (o, h, lo, c, v) in zip(frame.index.to_pydatetime(), rows, strict=True)
        ]
        regular = (ticker.history_metadata.get("currentTradingPeriod") or {}).get("regular") or {}
        start = regular.get("start")
        end = regular.get("end")
    # The session only applies when it is the one the latest bar belongs to, not a later day's.
    if bars and start is not None and end is not None and start <= bars[-1].time < end:
        return IntradaySeries(bars, start.to_pydatetime(), end.to_pydatetime())
    return IntradaySeries(bars)
