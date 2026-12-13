"""Asking Yahoo Finance's screener for the largest stocks, ETFs and funds of a market."""

from __future__ import annotations

import sys
import time
from typing import Any

from .config import MAX_OFFSET, PAGE, PAUSE_SECONDS


class YahooScreener:
    """Run Yahoo Finance screener queries a page at a time, pausing between requests."""

    def __init__(self, pause: float = PAUSE_SECONDS) -> None:
        self._pause = pause

    def fetch(self, query: Any, sort_field: str, limit: int) -> list[dict[str, Any]]:
        """Return up to ``limit`` quotes for a query, largest first."""
        import yfinance

        quotes: list[dict[str, Any]] = []
        offset = 0
        while len(quotes) < limit and offset < MAX_OFFSET:
            size = min(PAGE, limit - len(quotes))
            for attempt in range(3):
                try:
                    time.sleep(self._pause * (attempt + 1))
                    page = yfinance.screen(
                        query, offset=offset, size=size, sortField=sort_field, sortAsc=False
                    )
                    break
                except Exception as exc:
                    print(f"  retry {attempt + 1}: {exc}", file=sys.stderr)
            else:
                break
            found = page.get("quotes") or []
            quotes += found
            offset += size
            if len(found) < size or offset >= int(page.get("total") or 0):
                break
        return quotes

    def stocks(
        self, region: str, exchanges: list[str], limit: int, floor: float | None
    ) -> list[dict[str, Any]]:
        """Return the largest stocks of a region on the exchanges, by market cap."""
        import yfinance

        parts = [
            yfinance.EquityQuery("eq", ["region", region]),
            yfinance.EquityQuery("is-in", ["exchange", *exchanges]),
        ]
        if floor:
            parts.append(yfinance.EquityQuery("gte", ["intradaymarketcap", floor]))
        return self.fetch(yfinance.EquityQuery("and", parts), "intradaymarketcap", limit)

    def etfs(
        self, region: str, exchanges: list[str], limit: int, floor: float | None
    ) -> list[dict[str, Any]]:
        """Return the largest ETFs of a region on the exchanges, by fund size."""
        import yfinance

        parts = [
            yfinance.ETFQuery("eq", ["region", region]),
            yfinance.ETFQuery("is-in", ["exchange", *exchanges]),
        ]
        if floor:
            parts.append(yfinance.ETFQuery("gte", ["fundnetassets", floor]))
        return self.fetch(yfinance.ETFQuery("and", parts), "fundnetassets", limit)

    def funds(self, exchanges: list[str], limit: int) -> list[dict[str, Any]]:
        """Return the largest mutual funds listed on the exchanges, by fund size."""
        import yfinance

        query = yfinance.FundQuery("is-in", ["exchange", *exchanges])
        return self.fetch(query, "fundnetassets", limit)
