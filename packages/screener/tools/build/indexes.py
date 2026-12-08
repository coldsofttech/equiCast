"""Finding market indexes on Yahoo Finance's index screener page."""

from __future__ import annotations

import sys
import time

from .config import INDEX_PAGE, INDEX_PAGE_SIZE, PAUSE_SECONDS
from .rows import Row, quote_row


class IndexScraper:
    """Read index symbols from Yahoo's index screener, then look each one up for its details."""

    def __init__(self, pause: float = PAUSE_SECONDS) -> None:
        self._pause = pause

    def symbols(self, pages: int) -> list[str]:
        """Return the symbols on the first ``pages`` pages of Yahoo's index screener, in order."""
        import re
        import urllib.parse
        import urllib.request

        found: dict[str, None] = {}
        for page in range(pages):
            time.sleep(self._pause)
            url = INDEX_PAGE.format(start=page * INDEX_PAGE_SIZE, count=INDEX_PAGE_SIZE)
            request = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})  # noqa: S310
            with urllib.request.urlopen(request, timeout=30) as response:  # noqa: S310
                html = response.read().decode("utf-8", "replace")
            # Skip the market summary bar above the table: its links are not tagged as table rows.
            table = html[html.find("<table") :]
            symbols = list(dict.fromkeys(re.findall(r'href="/quote/(%5E[^/"?]+)/?"', table)))
            print(f"index page {page + 1}: {len(set(symbols))} symbols", file=sys.stderr)
            if not symbols:
                break
            found.update(dict.fromkeys(urllib.parse.unquote(symbol) for symbol in symbols))
        return list(found)

    def rows(self, symbols: list[str], country: str) -> list[Row]:
        """Look each symbol up (as its quote page does) for its full name and currency."""
        import yfinance

        rows = []
        for position, symbol in enumerate(symbols, 1):
            print(f"index {position}/{len(symbols)}: {symbol}", file=sys.stderr)
            time.sleep(self._pause)
            try:
                info = yfinance.Ticker(symbol).get_info()
            except Exception as exc:
                print(f"  skipped: {exc}", file=sys.stderr)
                continue
            row = quote_row(info, country, "INDEX")
            if row:
                row["exchange"] = ""
                rows.append(row)
        return rows
