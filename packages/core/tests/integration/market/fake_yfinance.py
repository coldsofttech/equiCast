"""The fake ``yfinance`` package: ``Ticker`` and ``Search``."""

import types
from typing import TYPE_CHECKING, Any

from .frames import pd

if TYPE_CHECKING:
    from .world import World


def fake_module(world: "World") -> types.ModuleType:
    root = types.ModuleType("yfinance")

    class Ticker:
        def __init__(self, symbol: str) -> None:
            self.symbol = symbol

        def _data(self) -> dict[str, Any]:
            return world.tickers.get(self.symbol, {})

        @property
        def info(self) -> dict[str, Any]:
            world._record("info", self.symbol)
            return dict(self._data().get("info", {}))

        @property
        def isin(self) -> str:
            return str(self._data().get("isin", ""))

        @property
        def dividends(self) -> Any:
            series = self._data().get("dividends")
            return series if series is not None else pd.Series(dtype=float)

        @property
        def history_metadata(self) -> dict[str, Any]:
            return dict(self._data().get("metadata", {}))

        @property
        def fast_info(self) -> Any:
            return self._data()["fast_info"]

        def get_dividends(self) -> Any:
            world._record("dividends", self.symbol)
            return self._data().get("dividends")

        def get_splits(self) -> Any:
            world._record("splits", self.symbol)
            return self._data().get("splits")

        def get_upgrades_downgrades(self) -> Any:
            world._record("ratings", self.symbol)
            return self._data().get("upgrades")

        def get_earnings_dates(self, limit: int = 12) -> Any:
            world._record("earnings", self.symbol)
            return self._data().get("earnings")

        def get_news(self, count: int = 10) -> Any:
            world._record("news", self.symbol)
            return self._data().get("news", [])

        def history(self, **kwargs: Any) -> Any:
            if "interval" in kwargs:
                world._record("intraday", self.symbol)
                return self._data()["hourly"].copy()
            world._record("history", self.symbol)
            return self._data()["daily"].copy()

    class Search:
        def __init__(self, query: str, max_results: int = 8, news_count: int = 8) -> None:
            world._record("search", query)
            needle = query.lower()
            found = [
                {
                    "symbol": symbol,
                    "quoteType": data["info"]["quoteType"],
                    "longname": data["info"].get("longName"),
                    "exchDisp": data["info"].get("exchange"),
                    "typeDisp": data["info"]["quoteType"].title(),
                }
                for symbol, data in world.tickers.items()
                if needle in symbol.lower() or needle in data["info"].get("longName", "").lower()
            ]
            found.append({"symbol": "AAPL240621C", "quoteType": "OPTION"})
            self.quotes = found[:max_results] if needle == "limit" else found

    root.Ticker = Ticker  # type: ignore[attr-defined]
    root.Search = Search  # type: ignore[attr-defined]
    return root
