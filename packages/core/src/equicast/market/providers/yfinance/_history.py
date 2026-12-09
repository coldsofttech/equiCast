"""Loads the daily price history Yahoo Finance has for an instrument."""

from __future__ import annotations

from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from equicast.market import PriceBar


def _load_history(symbol: str) -> list[PriceBar]:
    """Return every daily bar Yahoo Finance has for a symbol, oldest first.

    Prices are adjusted for splits and dividends, so growth includes reinvested income.

    Raises:
        MarketDataError: If Yahoo Finance cannot be reached or returns unusable data.
    """
    import yfinance  # type: ignore[import-untyped]

    from equicast.errors import MarketDataError
    from equicast.market import PriceBar

    try:
        frame = yfinance.Ticker(symbol).history(period="max", auto_adjust=True)
        frame = frame.dropna(subset=["Close"])
        return [
            PriceBar(
                day=day.date(),
                open=float(row["Open"]),
                high=float(row["High"]),
                low=float(row["Low"]),
                close=float(row["Close"]),
                volume=float(row["Volume"]),
            )
            for day, row in frame.iterrows()
        ]
    except Exception as exc:
        raise MarketDataError("could not load the price history from Yahoo Finance") from exc
