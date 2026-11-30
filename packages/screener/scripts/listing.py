#!/usr/bin/env python3
"""Rebuild the shipped listings: the securities the Screener starts from.

Writes TOML files under ``packages/screener/src/equicast_screener/listings``, one folder per region
and one file per type (``stocks.toml``, ``etfs.toml``, ``funds.toml``, ``indexes.toml``,
``currencies.toml``, ``futures.toml``, ``crypto.toml``). Review the diff and commit it. Needs the
network, and takes several minutes because requests are spaced out. Fetching from Yahoo Finance
needs ``yfinance`` (the market package's ``yfinance`` extra); if it is not installed the script
runs itself again under ``uv`` with it added, so nothing needs installing first.

Usage:
    uv run python packages/screener/scripts/listing.py [--region REGION ...] [--type TYPE ...]
        [--index-pages N]

``--index-pages N`` also adds the first N pages (100 indexes each) of Yahoo's US index screener
to ``us/indexes.toml``, looking each one up for its full name and currency (about 2 seconds each).

``--region`` is ``all`` (the default), ``global``, ``us``, ``uk``, ``europe``, ``americas``,
``asia-pacific`` or ``middle-east-africa``; ``--type`` is ``all`` (the default), ``equity``,
``etf``, ``mutualfund``, ``index``, ``currency``, ``future`` or ``cryptocurrency``. Both take
several values and ignore case. Only the files for what you ask for are rewritten.

Indexes and futures are listed by hand below, each under the country of its market (``us``, ``uk``,
``europe`` and so on); ``global`` holds the currencies and cryptocurrencies, which belong to no
single country. Everything else comes from Yahoo Finance's screener. US stocks and ETFs on
the main exchanges have a market cap or fund size of at least $50M, and the largest US mutual funds
are included. Everywhere else takes the largest N per market, because Yahoo's size filter is in
each market's own currency. Cross-listings on other exchanges are left out, and mutual funds are
those Yahoo lists on the market's own exchange (often under a Morningstar code such as
``0P000024Y9.L``).
"""

import argparse
import importlib.util
import json
import os
import re
import shutil
import subprocess
import sys
import time
import urllib.parse
import urllib.request
from collections.abc import Callable
from pathlib import Path
from typing import Any, NamedTuple

OUTPUT = Path(__file__).resolve().parent.parent / "src" / "equicast_screener" / "listings"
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

# Listings Yahoo's screener cannot list, kept here by hand: type -> (file, header, listings),
# each listing a (symbol, name, currency, region). An index or future goes in the folder of its
# country (``eu`` for a pan-European index, in europe); currencies and crypto are ``global``.
CURATED = {
    "INDEX": (
        "indexes.toml",
        "Well-known market indexes. Yahoo Finance writes an index with a leading caret.",
        (
            ("000001.SS", "SSE Composite Index", "CNY", "cn"),
            ("FTSEMIB.MI", "FTSE MIB", "EUR", "it"),
            ("^AEX", "AEX", "EUR", "nl"),
            ("^AXJO", "S&P/ASX 200", "AUD", "au"),
            ("^BFX", "BEL 20", "EUR", "be"),
            ("^BSESN", "S&P BSE SENSEX", "INR", "in"),
            ("^DJI", "Dow Jones Industrial Average", "USD", "us"),
            ("^FCHI", "CAC 40", "EUR", "fr"),
            ("^FTMC", "FTSE 250", "GBP", "gb"),
            ("^FTSE", "FTSE 100", "GBP", "gb"),
            ("^GDAXI", "DAX Performance Index", "EUR", "de"),
            ("^GSPC", "S&P 500", "USD", "us"),
            ("^GSPTSE", "S&P/TSX Composite Index", "CAD", "ca"),
            ("^HSI", "Hang Seng Index", "HKD", "hk"),
            ("^IBEX", "IBEX 35", "EUR", "es"),
            ("^IXIC", "NASDAQ Composite", "USD", "us"),
            ("^N225", "Nikkei 225", "JPY", "jp"),
            ("^NDX", "NASDAQ-100", "USD", "us"),
            ("^NSEI", "NIFTY 50", "INR", "in"),
            ("^OMX", "OMX Stockholm 30", "SEK", "se"),
            ("^RUT", "Russell 2000", "USD", "us"),
            ("^SSMI", "SMI", "CHF", "ch"),
            ("^STOXX", "STOXX Europe 600", "EUR", "eu"),
            ("^STOXX50E", "EURO STOXX 50", "EUR", "eu"),
            ("^VIX", "CBOE Volatility Index", "USD", "us"),
        ),
    ),
    "CURRENCY": (
        "currencies.toml",
        "Currency pairs of the major currencies against the dollar, euro and pound.",
        (
            ("EURAUD=X", "EUR/AUD (Euro to Australian Dollar)", "AUD", "global"),
            ("EURCAD=X", "EUR/CAD (Euro to Canadian Dollar)", "CAD", "global"),
            ("EURCHF=X", "EUR/CHF (Euro to Swiss Franc)", "CHF", "global"),
            ("EURCNY=X", "EUR/CNY (Euro to Chinese Yuan)", "CNY", "global"),
            ("EURDKK=X", "EUR/DKK (Euro to Danish Krone)", "DKK", "global"),
            ("EURGBP=X", "EUR/GBP (Euro to British Pound)", "GBP", "global"),
            ("EURHKD=X", "EUR/HKD (Euro to Hong Kong Dollar)", "HKD", "global"),
            ("EURINR=X", "EUR/INR (Euro to Indian Rupee)", "INR", "global"),
            ("EURJPY=X", "EUR/JPY (Euro to Japanese Yen)", "JPY", "global"),
            ("EURNOK=X", "EUR/NOK (Euro to Norwegian Krone)", "NOK", "global"),
            ("EURNZD=X", "EUR/NZD (Euro to New Zealand Dollar)", "NZD", "global"),
            ("EURSEK=X", "EUR/SEK (Euro to Swedish Krona)", "SEK", "global"),
            ("EURSGD=X", "EUR/SGD (Euro to Singapore Dollar)", "SGD", "global"),
            ("GBPAUD=X", "GBP/AUD (British Pound to Australian Dollar)", "AUD", "global"),
            ("GBPCAD=X", "GBP/CAD (British Pound to Canadian Dollar)", "CAD", "global"),
            ("GBPCHF=X", "GBP/CHF (British Pound to Swiss Franc)", "CHF", "global"),
            ("GBPCNY=X", "GBP/CNY (British Pound to Chinese Yuan)", "CNY", "global"),
            ("GBPDKK=X", "GBP/DKK (British Pound to Danish Krone)", "DKK", "global"),
            ("GBPHKD=X", "GBP/HKD (British Pound to Hong Kong Dollar)", "HKD", "global"),
            ("GBPINR=X", "GBP/INR (British Pound to Indian Rupee)", "INR", "global"),
            ("GBPJPY=X", "GBP/JPY (British Pound to Japanese Yen)", "JPY", "global"),
            ("GBPNOK=X", "GBP/NOK (British Pound to Norwegian Krone)", "NOK", "global"),
            ("GBPNZD=X", "GBP/NZD (British Pound to New Zealand Dollar)", "NZD", "global"),
            ("GBPSEK=X", "GBP/SEK (British Pound to Swedish Krona)", "SEK", "global"),
            ("GBPSGD=X", "GBP/SGD (British Pound to Singapore Dollar)", "SGD", "global"),
            ("USDAUD=X", "USD/AUD (US Dollar to Australian Dollar)", "AUD", "global"),
            ("USDCAD=X", "USD/CAD (US Dollar to Canadian Dollar)", "CAD", "global"),
            ("USDCHF=X", "USD/CHF (US Dollar to Swiss Franc)", "CHF", "global"),
            ("USDCNY=X", "USD/CNY (US Dollar to Chinese Yuan)", "CNY", "global"),
            ("USDDKK=X", "USD/DKK (US Dollar to Danish Krone)", "DKK", "global"),
            ("USDEUR=X", "USD/EUR (US Dollar to Euro)", "EUR", "global"),
            ("USDGBP=X", "USD/GBP (US Dollar to British Pound)", "GBP", "global"),
            ("USDHKD=X", "USD/HKD (US Dollar to Hong Kong Dollar)", "HKD", "global"),
            ("USDINR=X", "USD/INR (US Dollar to Indian Rupee)", "INR", "global"),
            ("USDJPY=X", "USD/JPY (US Dollar to Japanese Yen)", "JPY", "global"),
            ("USDNOK=X", "USD/NOK (US Dollar to Norwegian Krone)", "NOK", "global"),
            ("USDNZD=X", "USD/NZD (US Dollar to New Zealand Dollar)", "NZD", "global"),
            ("USDSEK=X", "USD/SEK (US Dollar to Swedish Krona)", "SEK", "global"),
            ("USDSGD=X", "USD/SGD (US Dollar to Singapore Dollar)", "SGD", "global"),
        ),
    ),
    "FUTURE": (
        "futures.toml",
        "Widely traded futures. Yahoo Finance writes a continuous contract with a trailing =F.",
        (
            ("BZ=F", "Brent Crude Oil", "USD", "gb"),
            ("CL=F", "Crude Oil WTI", "USD", "us"),
            ("ES=F", "E-mini S&P 500", "USD", "us"),
            ("GC=F", "Gold", "USD", "us"),
            ("HG=F", "Copper", "USD", "us"),
            ("KC=F", "Coffee", "USD", "us"),
            ("NG=F", "Natural Gas", "USD", "us"),
            ("NQ=F", "E-mini NASDAQ-100", "USD", "us"),
            ("PL=F", "Platinum", "USD", "us"),
            ("RTY=F", "E-mini Russell 2000", "USD", "us"),
            ("SB=F", "Sugar", "USD", "us"),
            ("SI=F", "Silver", "USD", "us"),
            ("YM=F", "E-mini Dow", "USD", "us"),
            ("ZC=F", "Corn", "USD", "us"),
            ("ZN=F", "10-Year T-Note", "USD", "us"),
            ("ZS=F", "Soybeans", "USD", "us"),
            ("ZW=F", "Wheat", "USD", "us"),
        ),
    ),
    "CRYPTOCURRENCY": (
        "crypto.toml",
        "The largest cryptocurrencies, priced in US dollars.",
        (
            ("ADA-USD", "Cardano USD", "USD", "global"),
            ("AVAX-USD", "Avalanche USD", "USD", "global"),
            ("BNB-USD", "BNB USD", "USD", "global"),
            ("BTC-USD", "Bitcoin USD", "USD", "global"),
            ("DOGE-USD", "Dogecoin USD", "USD", "global"),
            ("DOT-USD", "Polkadot USD", "USD", "global"),
            ("ETH-USD", "Ethereum USD", "USD", "global"),
            ("LINK-USD", "Chainlink USD", "USD", "global"),
            ("LTC-USD", "Litecoin USD", "USD", "global"),
            ("SOL-USD", "Solana USD", "USD", "global"),
            ("TRX-USD", "TRON USD", "USD", "global"),
            ("XRP-USD", "XRP USD", "USD", "global"),
        ),
    ),
}


class Market(NamedTuple):
    """One country's Yahoo exchanges, and how many of each kind to keep, largest first."""

    exchanges: list[str]
    stocks: int = 0
    etfs: int = 0
    funds: int = 0
    fund_exchanges: list[str] | None = None  # where the funds are listed, if not on ``exchanges``


UK = {"gb": Market(["LSE"], 800, 800, 1000)}
EUROPE = {
    "de": Market(["GER"], 500, 400, 500, ["FRA"]),
    "fr": Market(["PAR"], 400, 200),
    "nl": Market(["AMS"], 200, 100, 100),
    "es": Market(["MCE"], 150, 50),
    "it": Market(["MIL"], 250, 200, 60),
    "ch": Market(["EBS"], 250, 150, 400),
    "se": Market(["STO"], 400, 50),
    "no": Market(["OSL"], 250, 20),
    "dk": Market(["CPH"], 200, 20),
    "fi": Market(["HEL"], 200, 20),
    "be": Market(["BRU"], 150, 20),
    "at": Market(["VIE"], 100),
    "ie": Market(["ISE"], 80),
    "pt": Market(["LIS"], 60),
}
AMERICAS = {
    "ca": Market(["TOR"], 600, 300, 800),
    "mx": Market(["MEX"], 100, 40),
    "br": Market(["SAO"], 300, 50, 300),
    "ar": Market(["BUE"], 60),
    "cl": Market(["SGO"], 100),
    "co": Market(["BVC"], 40),
}
ASIA_PACIFIC = {
    "jp": Market(["JPX"], 800, 300, 500),
    "hk": Market(["HKG"], 600, 150, 300),
    "cn": Market(["SHH", "SHZ"], 800, 200),
    "in": Market(["NSI"], 800, 100),
    "au": Market(["ASX"], 600, 200),
    "nz": Market(["NZE"], 100),
    "kr": Market(["KSC", "KOE"], 500, 300),
    "tw": Market(["TAI", "TWO"], 500, 150),
    "sg": Market(["SES"], 150, 50),
    "my": Market(["KLS"], 200),
    "id": Market(["JKT"], 250),
    "th": Market(["SET"], 250),
    "ph": Market(["PHP"], 100),
    "vn": Market(["VSE"], 150),
    "pk": Market(["KAR"], 80),
    "lk": Market(["CSE"], 60),
}
MIDDLE_EAST_AFRICA = {
    "il": Market(["TLV"], 200, 0, 17),
    "sa": Market(["SAU"], 200),
    "ae": Market(["DFM"], 80),
    "qa": Market(["DOH"], 50),
    "kw": Market(["KUW"], 100),
    "za": Market(["JNB"], 250, 50, 150),
    "tr": Market(["IST"], 250),
    "eg": Market(["CAI"], 60),
}
# folder -> (the file's region label, its countries, a description)
AREAS = {
    "uk": ("gb", UK, "London Stock Exchange"),
    "europe": ("europe", EUROPE, "European"),
    "americas": ("americas", AMERICAS, "Americas (outside the US)"),
    "asia-pacific": ("asia-pacific", ASIA_PACIFIC, "Asia-Pacific"),
    "middle-east-africa": ("middle-east-africa", MIDDLE_EAST_AFRICA, "Middle East and African"),
}
# A file whose label is one of these spans several countries, so each group names its own.
MULTI_COUNTRY = {"europe", "americas", "asia-pacific", "middle-east-africa"}


def fetch(query: Any, sort_field: str, limit: int) -> list[dict[str, Any]]:
    """Return up to ``limit`` quotes for a query, largest first."""
    import yfinance

    quotes: list[dict[str, Any]] = []
    offset = 0
    while len(quotes) < limit and offset < MAX_OFFSET:
        size = min(PAGE, limit - len(quotes))
        for attempt in range(3):
            try:
                time.sleep(PAUSE_SECONDS * (attempt + 1))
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


def stocks(region: str, exchanges: list[str], limit: int, floor: float | None) -> list[Any]:
    import yfinance

    parts = [
        yfinance.EquityQuery("eq", ["region", region]),
        yfinance.EquityQuery("is-in", ["exchange", *exchanges]),
    ]
    if floor:
        parts.append(yfinance.EquityQuery("gte", ["intradaymarketcap", floor]))
    return fetch(yfinance.EquityQuery("and", parts), "intradaymarketcap", limit)


def etfs(region: str, exchanges: list[str], limit: int, floor: float | None) -> list[Any]:
    import yfinance

    parts = [
        yfinance.ETFQuery("eq", ["region", region]),
        yfinance.ETFQuery("is-in", ["exchange", *exchanges]),
    ]
    if floor:
        parts.append(yfinance.ETFQuery("gte", ["fundnetassets", floor]))
    return fetch(yfinance.ETFQuery("and", parts), "fundnetassets", limit)


def funds(exchanges: list[str], limit: int) -> list[Any]:
    import yfinance

    query = yfinance.FundQuery("is-in", ["exchange", *exchanges])
    return fetch(query, "fundnetassets", limit)


def entry(quote: dict[str, Any], region: str, kind: str) -> dict[str, str] | None:
    name = (quote.get("longName") or quote.get("shortName") or "").strip()
    symbol = (quote.get("symbol") or "").strip()
    if not name or not symbol:
        return None
    return {
        "symbol": symbol,
        "name": name,
        "type": kind,
        "exchange": quote.get("exchange") or "",
        "region": region,
        "currency": quote.get("currency") or "",
    }


def render(region: str, header: str, rows: list[dict[str, str]]) -> str:
    """Return the TOML for one file: the region and kind once at the top, then the symbols.

    A file that spans several countries has a group per country. Symbols are sorted within each
    list. The name, exchange and currency are left out: the market data vendor supplies them.
    """
    unique = {row["symbol"]: row for row in rows}
    kind = next(iter(unique.values()))["type"]

    def symbols(members: list[dict[str, str]]) -> list[str]:
        lines = ["symbols = ["]
        for row in sorted(members, key=lambda item: item["symbol"]):
            lines.append(f"  {json.dumps(row['symbol'], ensure_ascii=False)},")
        return [*lines, "]"]

    lines = [
        f"# {header}",
        "# Generated by packages/screener/scripts/listing.py; do not edit by hand.",
        "",
        f"region = {json.dumps(region)}",
        f"type = {json.dumps(kind)}",
    ]
    if region in MULTI_COUNTRY:
        groups: dict[str, list[dict[str, str]]] = {}
        for row in unique.values():
            groups.setdefault(row["region"], []).append(row)
        for country, members in sorted(groups.items()):
            lines += ["", "[[group]]", f"region = {json.dumps(country)}", *symbols(members)]
    else:
        lines += ["", *symbols(list(unique.values()))]
    return "\n".join(lines) + "\n"


def write(folder: str, name: str, region: str, header: str, rows: list[dict[str, str]]) -> None:
    """Write one file of listings, replacing the old one."""
    directory = OUTPUT / folder
    directory.mkdir(exist_ok=True)
    (directory / name).write_text(render(region, header, rows), encoding="utf-8")
    print(f"{folder}/{name}: {len({row['symbol'] for row in rows})} listings")


def collect(region: str, source: Callable[[], list[Any]], kind: str) -> list[dict[str, str]]:
    rows = [entry(quote, region, kind) for quote in source()]
    return [row for row in rows if row]


def build_us(kinds: set[str]) -> None:
    if "EQUITY" in kinds:
        rows = collect("us", lambda: stocks("us", US_EXCHANGES, MAX_OFFSET, MINIMUM), "EQUITY")
        write("us", "stocks.toml", "us", "US stocks of $50M or more.", rows)
    if "ETF" in kinds:
        rows = collect("us", lambda: etfs("us", US_EXCHANGES, MAX_OFFSET, MINIMUM), "ETF")
        write("us", "etfs.toml", "us", "US ETFs of $50M or more.", rows)
    if "MUTUALFUND" in kinds:
        rows = collect("us", lambda: funds(["NAS"], 2_000), "MUTUALFUND")
        write("us", "funds.toml", "us", "The 2,000 largest US mutual funds.", rows)


def build_area(folder: str, kinds: set[str]) -> None:
    label, markets, description = AREAS[folder]
    rows: dict[str, list[dict[str, str]]] = {kind: [] for kind in SCREENED}
    for country, market in markets.items():
        print(f"{folder}: {country}", file=sys.stderr)
        if market.stocks and "EQUITY" in kinds:
            rows["EQUITY"] += collect(
                country,
                lambda c=country, m=market: stocks(c, m.exchanges, m.stocks, None),
                "EQUITY",
            )
        if market.etfs and "ETF" in kinds:
            rows["ETF"] += collect(
                country, lambda c=country, m=market: etfs(c, m.exchanges, m.etfs, None), "ETF"
            )
        if market.funds and "MUTUALFUND" in kinds:
            rows["MUTUALFUND"] += collect(
                country,
                lambda m=market: funds(m.fund_exchanges or m.exchanges, m.funds),
                "MUTUALFUND",
            )
    for kind, (name, noun) in SCREENED.items():
        if rows[kind]:
            write(folder, name, label, f"The largest {description} {noun}.", rows[kind])


def index_symbols(pages: int) -> list[str]:
    """Return the symbols on the first ``pages`` pages of Yahoo's index screener, in order."""
    found: dict[str, None] = {}
    for page in range(pages):
        time.sleep(PAUSE_SECONDS)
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


def index_rows(symbols: list[str], country: str) -> list[dict[str, str]]:
    """Look each symbol up (as its quote page does) for its full name and currency."""
    import yfinance

    rows = []
    for position, symbol in enumerate(symbols, 1):
        print(f"index {position}/{len(symbols)}: {symbol}", file=sys.stderr)
        time.sleep(PAUSE_SECONDS)
        try:
            info = yfinance.Ticker(symbol).get_info()
        except Exception as exc:
            print(f"  skipped: {exc}", file=sys.stderr)
            continue
        row = entry(info, country, "INDEX")
        if row:
            row["exchange"] = ""
            rows.append(row)
    return rows


def folder_of(country: str) -> tuple[str, str]:
    """Return the folder a country's listings go in, and the region label of its files."""
    if country == "global":
        return "global", "global"
    if country == "us":
        return "us", "us"
    if country == "eu":
        return "europe", "europe"
    for folder, (label, markets, _) in AREAS.items():
        if country in markets:
            return folder, label
    raise SystemExit(f"no folder for the region {country!r}")


def build_curated(
    folders: set[str], kinds: set[str], scraped: dict[str, list[dict[str, str]]] | None = None
) -> None:
    """Write the hand-kept listings of the chosen kinds into the chosen regions' folders.

    ``scraped`` holds extra index rows per folder, merged with the hand-kept ones. A folder left
    with none of a kind has any older file for it removed.
    """
    for kind, (name, header, listed) in CURATED.items():
        if kind not in kinds:
            continue
        by_folder: dict[str, tuple[str, list[dict[str, str]]]] = {}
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
                write(folder, name, region, header, rows)
            else:
                (OUTPUT / folder / name).unlink(missing_ok=True)


def ensure_yfinance() -> None:
    """Make ``yfinance`` importable, running this script again under uv with it added if not."""
    if importlib.util.find_spec("yfinance") is not None:
        return
    if os.environ.get(RERUN_MARKER):
        raise SystemExit("yfinance could not be installed; install it and run this again")
    if shutil.which("uv") is None:
        raise SystemExit("yfinance is not installed; install it (pip install yfinance) or uv")
    print("yfinance is not installed; running again under uv with it added", file=sys.stderr)
    command = ["uv", "run", "--with", YFINANCE_REQUIREMENT, "python", *sys.argv]
    env = {**os.environ, RERUN_MARKER: "1"}
    result = subprocess.run(command, env=env, check=False)  # noqa: S603 - this script, under uv
    raise SystemExit(result.returncode)


def choices(values: list[str], allowed: list[str], what: str) -> list[str]:
    """Return the values, lower case, with ``all`` standing for every allowed one."""
    wanted = [value.lower() for value in values]
    unknown = sorted(set(wanted) - {"all", *allowed})
    if unknown:
        raise SystemExit(f"unknown {what}: {', '.join(unknown)}; use all or {', '.join(allowed)}")
    return allowed if "all" in wanted else [value for value in allowed if value in wanted]


TYPE_NOTES = {
    "equity": "stocks",
    "etf": "exchange-traded funds",
    "mutualfund": "mutual funds",
    "index": "market indexes",
    "currency": "currency pairs",
    "future": "futures",
    "cryptocurrency": "cryptocurrencies",
}


def usage_notes(regions: list[str]) -> str:
    """Return the help text that lists every region (with its countries) and every type."""
    lines = ["regions (--region, one or more):", "  all".ljust(24) + "every region below (default)"]
    for region in regions:
        if region == "global":
            note = "currencies and cryptocurrencies (no single country)"
        elif region == "us":
            note = "United States"
        else:
            note = "United Kingdom (gb)" if region == "uk" else ", ".join(AREAS[region][1])
        lines.append(f"  {region}".ljust(24) + note)
    lines += ["", "types (--type, one or more):", "  all".ljust(24) + "every type below (default)"]
    lines += [f"  {kind}".ljust(24) + note for kind, note in TYPE_NOTES.items()]
    lines += ["", "Only the files for the chosen regions and types are rewritten."]
    return "\n".join(lines)


def main() -> None:
    regions = ["global", "us", *AREAS]
    types = [*SCREENED, *CURATED]
    parser = argparse.ArgumentParser(
        description="Rebuild the shipped listings.",
        epilog=usage_notes(regions),
        formatter_class=argparse.RawDescriptionHelpFormatter,
    )
    parser.add_argument(
        "--region",
        nargs="+",
        default=["all"],
        metavar="REGION",
        help="one or more of: all, " + ", ".join(regions) + " (default: all)",
    )
    parser.add_argument(
        "--type",
        nargs="+",
        default=["all"],
        metavar="TYPE",
        help="one or more of: all, " + ", ".join(types).lower() + " (default: all)",
    )
    parser.add_argument(
        "--index-pages",
        type=int,
        default=0,
        metavar="N",
        help="also scrape the first N pages (100 each) of Yahoo's US index screener into us",
    )
    args = parser.parse_args()
    wanted_regions = choices(args.region, regions, "region")
    kinds = {kind.upper() for kind in choices(args.type, [kind.lower() for kind in types], "type")}
    screened = any(kind in SCREENED for kind in kinds)
    if screened and any(region != "global" for region in wanted_regions):
        ensure_yfinance()
    scraped: dict[str, list[dict[str, str]]] = {}
    if args.index_pages and "INDEX" in kinds and "us" in wanted_regions:
        ensure_yfinance()
        scraped["us"] = index_rows(index_symbols(args.index_pages), "us")
    build_curated(set(wanted_regions), kinds, scraped)
    for region in wanted_regions:
        if region == "us":
            build_us(kinds)
        elif region != "global":
            build_area(region, kinds)


if __name__ == "__main__":
    main()
