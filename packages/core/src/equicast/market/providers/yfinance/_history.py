"""Loads the daily price history Yahoo Finance has for an instrument."""

from __future__ import annotations

from typing import TYPE_CHECKING

from equicast.market.providers.yfinance._guard import _vendor_call

if TYPE_CHECKING:
    from equicast.market import PriceBar


def _load_history(symbol: str) -> list[PriceBar]:
    """Return every daily bar Yahoo Finance has for a symbol, oldest first.

    Prices are adjusted for splits and dividends, so growth includes reinvested income.

    Raises:
        MarketDataError: If Yahoo Finance cannot be reached or returns unusable data.
    """
    import yfinance  # type: ignore[import-untyped]

    from equicast.market import PriceBar

    with _vendor_call("could not load the price history from Yahoo Finance"):
        frame = yfinance.Ticker(symbol).history(period="max", auto_adjust=True)
        frame = frame.dropna(subset=["Close"])
        rows = frame[["Open", "High", "Low", "Close", "Volume"]].to_numpy(dtype=float).tolist()
        return [
            PriceBar(day=day.date(), open=o, high=h, low=lo, close=c, volume=v)
            for day, (o, h, lo, c, v) in zip(frame.index, rows, strict=True)
        ]
