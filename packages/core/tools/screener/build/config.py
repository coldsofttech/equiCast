"""Where the listings go, how Yahoo Finance is asked for them, and what each type is called."""

from pathlib import Path

OUTPUT = Path(__file__).resolve().parents[3] / "src" / "equicast" / "screener" / "_listings"
YFINANCE_REQUIREMENT = "yfinance>=0.2.40"  # as in the market package's ``yfinance`` extra
RERUN_MARKER = "EQUICAST_LISTING_UNDER_UV"
PAGE = 250
MAX_OFFSET = 10_000  # Yahoo stops paging here
PAUSE_SECONDS = 1.5
MINIMUM = 50_000_000
US_EXCHANGES = ["NMS", "NYQ", "NGM", "NCM", "ASE", "PCX", "BTS"]
INDEX_PAGE = "https://uk.finance.yahoo.com/research-hub/screener/index/?start={start}&count={count}"
INDEX_PAGE_SIZE = 100
# What a screener file holds: its type, its file name and the noun used in its header.
SCREENED = {
    "EQUITY": ("stocks.toml", "stocks"),
    "ETF": ("etfs.toml", "ETFs"),
    "MUTUALFUND": ("funds.toml", "mutual funds"),
}
TYPE_NOTES = {
    "equity": "stocks",
    "etf": "exchange-traded funds",
    "mutualfund": "mutual funds",
    "index": "market indexes",
    "currency": "currency pairs",
    "future": "futures",
    "cryptocurrency": "cryptocurrencies",
}
