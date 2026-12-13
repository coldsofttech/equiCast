"""Building the listing files: those screened from Yahoo Finance and those kept by hand."""

from __future__ import annotations

import sys
from typing import Any

from .config import MAX_OFFSET, MINIMUM, SCREENED, US_EXCHANGES
from .curated import CURATED
from .markets import AREAS, folder_of
from .rows import Row, quote_row
from .writer import ListingWriter
from .yahoo import YahooScreener


class ScreenedBuilder:
    """Write the stocks, ETFs and funds that Yahoo's screener lists, for the US and each area."""

    def __init__(self, writer: ListingWriter, yahoo: YahooScreener) -> None:
        self._writer = writer
        self._yahoo = yahoo

    @staticmethod
    def _rows(region: str, quotes: list[dict[str, Any]], kind: str) -> list[Row]:
        rows = [quote_row(quote, region, kind) for quote in quotes]
        return [row for row in rows if row]

    def build_us(self, kinds: set[str]) -> None:
        """Write the US stocks, ETFs and mutual funds of the chosen kinds."""
        yahoo, writer = self._yahoo, self._writer
        if "EQUITY" in kinds:
            quotes = yahoo.stocks("us", US_EXCHANGES, MAX_OFFSET, MINIMUM)
            rows = self._rows("us", quotes, "EQUITY")
            writer.write("us", "stocks.toml", "us", "US stocks of $50M or more.", rows)
        if "ETF" in kinds:
            quotes = yahoo.etfs("us", US_EXCHANGES, MAX_OFFSET, MINIMUM)
            rows = self._rows("us", quotes, "ETF")
            writer.write("us", "etfs.toml", "us", "US ETFs of $50M or more.", rows)
        if "MUTUALFUND" in kinds:
            rows = self._rows("us", yahoo.funds(["NAS"], 2_000), "MUTUALFUND")
            writer.write("us", "funds.toml", "us", "The 2,000 largest US mutual funds.", rows)

    def build_area(self, folder: str, kinds: set[str]) -> None:
        """Write the chosen kinds for every market of one area's folder."""
        label, markets, description = AREAS[folder]
        rows: dict[str, list[Row]] = {kind: [] for kind in SCREENED}
        for country, market in markets.items():
            print(f"{folder}: {country}", file=sys.stderr)
            if market.stocks and "EQUITY" in kinds:
                quotes = self._yahoo.stocks(country, market.exchanges, market.stocks, None)
                rows["EQUITY"] += self._rows(country, quotes, "EQUITY")
            if market.etfs and "ETF" in kinds:
                quotes = self._yahoo.etfs(country, market.exchanges, market.etfs, None)
                rows["ETF"] += self._rows(country, quotes, "ETF")
            if market.funds and "MUTUALFUND" in kinds:
                exchanges = market.fund_exchanges or market.exchanges
                quotes = self._yahoo.funds(exchanges, market.funds)
                rows["MUTUALFUND"] += self._rows(country, quotes, "MUTUALFUND")
        for kind, (name, noun) in SCREENED.items():
            if rows[kind]:
                self._writer.write(
                    folder, name, label, f"The largest {description} {noun}.", rows[kind]
                )


class CuratedBuilder:
    """Write the hand-kept listings: indexes, currencies, futures and cryptocurrencies."""

    def __init__(self, writer: ListingWriter) -> None:
        self._writer = writer

    def build(
        self, folders: set[str], kinds: set[str], scraped: dict[str, list[Row]] | None = None
    ) -> None:
        """Write the hand-kept listings of the chosen kinds into the chosen regions' folders.

        ``scraped`` holds extra index rows per folder, merged with the hand-kept ones. A folder
        left with none of a kind has any older file for it removed.
        """
        for kind, (name, header, listed) in CURATED.items():
            if kind not in kinds:
                continue
            by_folder: dict[str, tuple[str, list[Row]]] = {}
            for symbol, label, currency, country in listed:
                folder, region = folder_of(country)
                rows = by_folder.setdefault(folder, (region, []))[1]
                rows.append(
                    {
                        "symbol": symbol,
                        "name": label,
                        "type": kind,
                        "exchange": "",
                        "region": country,
                        "currency": currency,
                    }
                )
            if kind == "INDEX":
                for folder, extra in (scraped or {}).items():
                    region = by_folder.setdefault(folder, (folder_of(extra[0]["region"])[1], []))[0]
                    by_folder[folder] = (region, by_folder[folder][1] + extra)
            for folder in sorted(folders):
                if folder in by_folder:
                    region, rows = by_folder[folder]
                    self._writer.write(folder, name, region, header, rows)
                else:
                    self._writer.remove(folder, name)
