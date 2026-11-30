"""The Screener's local data: every known security, with the figures last fetched for it.

It lives in its own SQLite file next to the app's database, because everything in it can be
fetched again: deleting the file only means the next refresh starts from scratch.
"""

import sqlite3
import threading
from collections.abc import Iterable, Iterator, Sequence
from contextlib import contextmanager
from pathlib import Path
from typing import Any

from equicast_market import Snapshot
from equicast_screener.models import Listing, Lookup, ScreenerPage, ScreenerRow, ScreenFilter

_SCHEMA = """
CREATE TABLE IF NOT EXISTS instruments (
    symbol TEXT PRIMARY KEY,
    name TEXT NOT NULL,
    type TEXT NOT NULL,
    exchange TEXT NOT NULL DEFAULT '',
    region TEXT NOT NULL DEFAULT '',
    currency TEXT NOT NULL DEFAULT '',
    price REAL,
    change_percent REAL,
    market_cap REAL,
    market_cap_usd REAL,
    pe_ratio REAL,
    dividend_yield REAL,
    avg_volume REAL,
    fundamentals_at REAL,
    identity_at REAL,
    is_primary INTEGER NOT NULL DEFAULT 1,
    sector TEXT NOT NULL DEFAULT '',
    industry TEXT NOT NULL DEFAULT '',
    profiled_at REAL,
    website TEXT NOT NULL DEFAULT '',
    cagr REAL,
    cagr_at REAL,
    trend TEXT,
    updated_at REAL,
    failed_at REAL
);
CREATE INDEX IF NOT EXISTS instruments_type_cap ON instruments (type, market_cap_usd);
CREATE INDEX IF NOT EXISTS instruments_region ON instruments (type, region);
CREATE TABLE IF NOT EXISTS meta (key TEXT PRIMARY KEY, value TEXT NOT NULL);
"""

# The kinds a website is looked up for: the company's, or the family of a fund.
_WEBSITE_TYPES = "('EQUITY', 'ETF', 'MUTUALFUND')"
_COLUMNS = (
    "symbol, name, type, exchange, region, currency, price, change_percent, "
    "market_cap_usd, pe_ratio, dividend_yield, cagr, website, trend"
)
_SORTS = {
    "market_cap": "market_cap_usd",
    "price": "price",
    "change": "change_percent",
    "cagr": "cagr",
    "symbol": "symbol",
    "name": "name",
}


def _add_missing_columns(db: sqlite3.Connection) -> None:
    """Add the columns a database made by an older version lacks."""
    have = {record[1] for record in db.execute("PRAGMA table_info(instruments)")}
    for column, definition in (
        ("avg_volume", "REAL"),
        ("fundamentals_at", "REAL"),
        ("identity_at", "REAL"),
        ("is_primary", "INTEGER NOT NULL DEFAULT 1"),
        ("sector", "TEXT NOT NULL DEFAULT ''"),
        ("industry", "TEXT NOT NULL DEFAULT ''"),
        ("profiled_at", "REAL"),
        ("website", "TEXT NOT NULL DEFAULT ''"),
        ("cagr", "REAL"),
        ("cagr_at", "REAL"),
        ("trend", "TEXT"),
    ):
        if column not in have:
            db.execute(f"ALTER TABLE instruments ADD COLUMN {column} {definition}")


def _row(record: sqlite3.Row) -> ScreenerRow:
    return ScreenerRow(
        symbol=record["symbol"],
        name=record["name"],
        instrument_type=record["type"],
        exchange=record["exchange"],
        region=record["region"],
        currency=record["currency"],
        price=record["price"],
        change_percent=record["change_percent"],
        market_cap_usd=record["market_cap_usd"],
        pe_ratio=record["pe_ratio"],
        dividend_yield=record["dividend_yield"],
        cagr=record["cagr"],
        website=record["website"],
        trend=tuple(float(value) for value in (record["trend"] or "").split(",") if value),
    )


def _validate(criteria: ScreenFilter) -> None:
    from equicast_screener.errors import ScreenerError
    from equicast_screener.listings.catalog import INSTRUMENT_TYPES
    from equicast_screener.sync import MAX_OFFSET, MAX_PAGE_SIZE

    if criteria.instrument_type not in INSTRUMENT_TYPES:
        raise ScreenerError(f"type must be one of: {', '.join(sorted(INSTRUMENT_TYPES))}")
    if criteria.sort not in _SORTS:
        raise ScreenerError(f"sort must be one of: {', '.join(_SORTS)}")
    if not 1 <= criteria.size <= MAX_PAGE_SIZE:
        raise ScreenerError(f"size must be between 1 and {MAX_PAGE_SIZE}")
    if not 0 <= criteria.offset <= MAX_OFFSET:
        raise ScreenerError(f"offset must be between 0 and {MAX_OFFSET}")
    for name, low, high in (
        ("market cap", criteria.market_cap_min, criteria.market_cap_max),
        ("price", criteria.price_min, criteria.price_max),
        ("change", criteria.change_min, criteria.change_max),
    ):
        if low is not None and high is not None and low > high:
            raise ScreenerError(f"{name} minimum must not exceed its maximum")


def _max_market_cap() -> float:
    from equicast_screener.sync import MAX_MARKET_CAP_USD

    return MAX_MARKET_CAP_USD


def _plausible(
    market_cap_usd: float | None,
    price: float | None = None,
    average_volume: float | None = None,
    currency: str = "",
    rate: float | None = None,
) -> float | None:
    """Return the market cap, or ``None`` for one that cannot be real.

    That is one larger than any company, or one far larger than what the stock trades: a company
    worth trillions that changes hands for a few hundred dollars a day is a data error.
    """
    from equicast_screener.currencies import MINOR_DIVISORS
    from equicast_screener.duplicates import MIN_TURNOVER

    if market_cap_usd is None or market_cap_usd > _max_market_cap():
        return None
    if price is not None and average_volume is not None and rate is not None:
        traded = price * average_volume * rate / MINOR_DIVISORS.get(currency, 1)
        if traded < market_cap_usd * MIN_TURNOVER:
            return None
    return market_cap_usd


def _like(text: str) -> str:
    escaped = text.replace("\\", "\\\\").replace("%", "\\%").replace("_", "\\_")
    return f"%{escaped}%"


class ScreenerStore:
    """Read and write the Screener's securities."""

    def __init__(self, path: Path) -> None:
        self._path = path
        self._ready = False
        self._lock = threading.Lock()

    @contextmanager
    def _connect(self) -> Iterator[sqlite3.Connection]:
        with self._lock:
            if not self._ready:
                self._path.parent.mkdir(parents=True, exist_ok=True)
                with sqlite3.connect(self._path) as setup:
                    setup.execute("PRAGMA journal_mode=WAL")
                    setup.executescript(_SCHEMA)
                    _add_missing_columns(setup)
                self._ready = True
        connection = sqlite3.connect(self._path, timeout=30)
        connection.row_factory = sqlite3.Row
        try:
            with connection:
                yield connection
        finally:
            connection.close()

    def sync_listings(self, listings: Iterable[Listing]) -> int:
        """Make the stored securities match the listings; return how many there are.

        A new listing is added with no figures, a known one keeps its figures and has its type and
        region updated, and one that is no longer listed is removed. The name, exchange and
        currency of a listing are the vendor's once it has given them (see ``apply``); until then
        the listing's own are kept.
        """
        rows = [
            (
                item.symbol,
                item.name,
                item.instrument_type,
                item.exchange,
                item.region,
                item.currency,
            )
            for item in listings
        ]
        with self._connect() as db:
            db.execute("CREATE TEMP TABLE listed (symbol TEXT PRIMARY KEY)")
            db.executemany(
                "INSERT INTO instruments (symbol, name, type, exchange, region, currency)"
                " VALUES (?, ?, ?, ?, ?, ?)"
                " ON CONFLICT(symbol) DO UPDATE SET type = excluded.type, region = excluded.region,"
                " name = CASE WHEN identity_at IS NULL AND excluded.name != ''"
                " THEN excluded.name ELSE name END,"
                " exchange = CASE WHEN identity_at IS NULL AND excluded.exchange != ''"
                " THEN excluded.exchange ELSE exchange END,"
                " currency = CASE WHEN identity_at IS NULL AND excluded.currency != ''"
                " THEN excluded.currency ELSE currency END",
                rows,
            )
            db.executemany("INSERT OR IGNORE INTO listed VALUES (?)", [(row[0],) for row in rows])
            db.execute("DELETE FROM instruments WHERE symbol NOT IN (SELECT symbol FROM listed)")
            db.execute("DROP TABLE listed")
            return int(db.execute("SELECT COUNT(*) FROM instruments").fetchone()[0])

    def due(self, fresh_before: float, retry_before: float, limit: int | None = None) -> list[str]:
        """Return the symbols to fetch: never fetched first, then the oldest.

        A symbol fetched since ``fresh_before``, or one the vendor did not know since
        ``retry_before``, is left out.
        """
        sql = (
            "SELECT symbol FROM instruments"
            " WHERE (updated_at IS NULL OR updated_at < ?) AND (failed_at IS NULL OR failed_at < ?)"
            " ORDER BY updated_at IS NOT NULL, updated_at, symbol"
        )
        args: list[Any] = [fresh_before, retry_before]
        if limit is not None:
            sql += " LIMIT ?"
            args.append(limit)
        with self._connect() as db:
            return [record[0] for record in db.execute(sql, args)]

    def apply(
        self,
        requested: list[str],
        found: list[Snapshot],
        rates: dict[str, float],
        now: float,
        fundamentals_before: float | None = None,
        identity_before: float | None = None,
    ) -> None:
        """Store the figures for the symbols found and note the others as unknown.

        The price and the day change are always stored. The market cap, P/E, dividend yield and
        average volume are stored only for rows whose were fetched before ``fundamentals_before``
        (or never); leave it out to store them for every row. The name, exchange, currency,
        sector and industry follow the same rule with ``identity_before`` (and a stock with no
        sector yet gets the vendor's at once), and are left as they were when the vendor has none.

        ``rates`` gives the US dollars one unit of a currency is worth, by currency code.
        """
        known = {snapshot.symbol.upper() for snapshot in found}
        with self._connect() as db:
            for snapshot in found:
                symbol = snapshot.symbol.upper()
                db.execute(
                    "UPDATE instruments SET price = ?, change_percent = ?,"
                    " updated_at = ?, failed_at = NULL WHERE symbol = ?",
                    (snapshot.price, snapshot.change_percent, now, symbol),
                )
                db.execute(
                    "UPDATE instruments SET"
                    " name = CASE WHEN ? = '' THEN name ELSE ? END,"
                    " exchange = CASE WHEN ? = '' THEN exchange ELSE ? END,"
                    " currency = CASE WHEN ? = '' THEN currency ELSE ? END,"
                    " sector = CASE WHEN ? = '' THEN sector ELSE ? END,"
                    " industry = CASE WHEN ? = '' THEN industry ELSE ? END,"
                    " identity_at = ? WHERE symbol = ? AND (? IS NULL OR identity_at IS NULL"
                    " OR identity_at < ? OR (sector = '' AND ? != ''))",
                    (
                        snapshot.name,
                        snapshot.name,
                        snapshot.exchange,
                        snapshot.exchange,
                        snapshot.currency,
                        snapshot.currency,
                        snapshot.sector,
                        snapshot.sector,
                        snapshot.industry,
                        snapshot.industry,
                        now,
                        symbol,
                        identity_before,
                        identity_before,
                        snapshot.sector,
                    ),
                )
                rate = rates.get(snapshot.currency)
                cap = snapshot.market_cap
                converted = cap * rate if cap is not None and rate is not None else None
                db.execute(
                    "UPDATE instruments SET market_cap = ?, market_cap_usd = ?, pe_ratio = ?,"
                    " dividend_yield = ?, avg_volume = ?, fundamentals_at = ?"
                    " WHERE symbol = ? AND (? IS NULL OR fundamentals_at IS NULL"
                    " OR fundamentals_at < ?)",
                    (
                        cap,
                        _plausible(
                            converted,
                            snapshot.price,
                            snapshot.average_volume,
                            snapshot.currency,
                            rate,
                        ),
                        snapshot.pe_ratio,
                        snapshot.dividend_yield,
                        snapshot.average_volume,
                        now,
                        symbol,
                        fundamentals_before,
                        fundamentals_before,
                    ),
                )
            db.executemany(
                "UPDATE instruments SET failed_at = ? WHERE symbol = ?",
                [(now, symbol) for symbol in requested if symbol.upper() not in known],
            )

    def mark_primary(self, rates: dict[str, float]) -> int:
        """Mark each stock listed on several exchanges as main or a copy; return the copies.

        A company's copies are hidden from a screen unless it asks for them (see
        ``equicast_screener.duplicates``).
        """
        from equicast_screener.duplicates import Listed, secondary_listings

        with self._connect() as db:
            records = db.execute(
                "SELECT symbol, name, exchange, currency, price, avg_volume, market_cap_usd"
                " FROM instruments WHERE type = 'EQUITY' AND market_cap_usd IS NOT NULL"
            ).fetchall()
            copies = secondary_listings(
                (
                    Listed(
                        symbol=record["symbol"],
                        name=record["name"],
                        exchange=record["exchange"],
                        currency=record["currency"],
                        price=record["price"],
                        average_volume=record["avg_volume"],
                        market_cap_usd=record["market_cap_usd"],
                    )
                    for record in records
                ),
                rates,
            )
            db.execute("UPDATE instruments SET is_primary = 1 WHERE is_primary = 0")
            db.executemany(
                "UPDATE instruments SET is_primary = 0 WHERE symbol = ?",
                [(symbol,) for symbol in copies],
            )
        return len(copies)

    def currencies(self) -> set[str]:
        """Return the currencies the stored securities are quoted in."""
        with self._connect() as db:
            return {
                record[0]
                for record in db.execute("SELECT DISTINCT currency FROM instruments")
                if record[0]
            }

    def convert_missing(self, rates: dict[str, float]) -> None:
        """Fill in the dollar market cap of rows that have a market cap but no rate yet.

        A market cap that cannot be real (see ``_plausible``) is left empty, as it was when the
        row was stored with a rate.
        """
        from equicast_screener.currencies import MINOR_DIVISORS
        from equicast_screener.duplicates import MIN_TURNOVER

        with self._connect() as db:
            for currency, rate in rates.items():
                db.execute(
                    "UPDATE instruments SET market_cap_usd = market_cap * ?"
                    " WHERE currency = ? AND market_cap IS NOT NULL AND market_cap_usd IS NULL"
                    " AND market_cap * ? <= ?"
                    " AND (price IS NULL OR avg_volume IS NULL"
                    " OR price * avg_volume * ? / ? >= market_cap * ? * ?)",
                    (
                        rate,
                        currency,
                        rate,
                        _max_market_cap(),
                        rate,
                        MINOR_DIVISORS.get(currency, 1),
                        rate,
                        MIN_TURNOVER,
                    ),
                )

    def unconverted_currencies(self) -> set[str]:
        """Return the currencies of rows that have a market cap but no dollar market cap."""
        with self._connect() as db:
            return {
                record[0]
                for record in db.execute(
                    "SELECT DISTINCT currency FROM instruments"
                    " WHERE market_cap IS NOT NULL AND market_cap_usd IS NULL AND currency != ''"
                )
            }

    def counts(self) -> tuple[int, int]:
        """Return how many securities there are, and how many have figures."""
        with self._connect() as db:
            total, ready = db.execute("SELECT COUNT(*), COUNT(price) FROM instruments").fetchone()
        return int(total), int(ready)

    def query(self, criteria: ScreenFilter) -> ScreenerPage:
        """Return a page of the securities with figures that meet the criteria.

        Raises:
            ScreenerError: If the type or sort is not one the Screener offers, a range is
                reversed, or the page is out of range.
        """
        _validate(criteria)
        where = ["type = ?", "price IS NOT NULL"]
        if not criteria.include_duplicates:
            where.append("is_primary = 1")
        args: list[Any] = [criteria.instrument_type]
        if criteria.region:
            where.append("region = ?")
            args.append(criteria.region)
        if criteria.exchange:
            where.append("exchange = ?")
            args.append(criteria.exchange)
        if criteria.sector:
            where.append("sector = ?")
            args.append(criteria.sector)
        if criteria.industry:
            where.append("industry = ?")
            args.append(criteria.industry)
        if criteria.text:
            where.append("(symbol LIKE ? ESCAPE '\\' OR name LIKE ? ESCAPE '\\')")
            args += [_like(criteria.text)] * 2
        bounds = (
            ("market_cap_usd >= ?", criteria.market_cap_min),
            ("market_cap_usd <= ?", criteria.market_cap_max),
            ("price >= ?", criteria.price_min),
            ("price <= ?", criteria.price_max),
            ("pe_ratio > 0 AND pe_ratio <= ?", criteria.pe_max),
            ("dividend_yield >= ?", criteria.dividend_yield_min),
            ("cagr >= ?", criteria.cagr_min),
            ("change_percent >= ?", criteria.change_min),
            ("change_percent <= ?", criteria.change_max),
        )
        for clause, value in bounds:
            if value is not None:
                where.append(clause)
                args.append(value)
        condition = " AND ".join(where)
        column = _SORTS[criteria.sort]
        direction = "ASC" if criteria.ascending else "DESC"
        with self._connect() as db:
            total = db.execute(
                f"SELECT COUNT(*) FROM instruments WHERE {condition}",  # noqa: S608 - fixed names
                args,
            ).fetchone()
            records = db.execute(
                f"SELECT {_COLUMNS} FROM instruments WHERE {condition}"  # noqa: S608 - fixed names
                f" ORDER BY {column} IS NULL, {column} {direction}, symbol"
                " LIMIT ? OFFSET ?",
                [*args, criteria.size, criteria.offset],
            ).fetchall()
        return ScreenerPage(rows=tuple(_row(record) for record in records), total=int(total[0]))

    def exchanges(self, instrument_type: str, region: str | None = None) -> list[tuple[str, int]]:
        """Return the exchanges of a type's securities with figures and how many each has.

        Largest first; limited to one region when given.
        """
        sql = (
            "SELECT exchange, COUNT(*) FROM instruments"
            " WHERE type = ? AND price IS NOT NULL AND exchange != ''"
        )
        args: list[Any] = [instrument_type]
        if region:
            sql += " AND region = ?"
            args.append(region)
        sql += " GROUP BY exchange ORDER BY COUNT(*) DESC, exchange"
        with self._connect() as db:
            return [(str(record[0]), int(record[1])) for record in db.execute(sql, args)]

    def sectors(self, instrument_type: str) -> list[tuple[str, int]]:
        """Return the sectors of a type's securities with figures and how many each has, by name."""
        return self._groups("sector", instrument_type, None)

    def industries(self, instrument_type: str, sector: str | None = None) -> list[tuple[str, int]]:
        """Return the industries of a type's securities, in one sector when given, by name."""
        return self._groups("industry", instrument_type, sector)

    def _groups(
        self, column: str, instrument_type: str, sector: str | None
    ) -> list[tuple[str, int]]:
        sql = (
            f"SELECT {column}, COUNT(*) FROM instruments"  # noqa: S608 - fixed names
            f" WHERE type = ? AND price IS NOT NULL AND {column} != ''"
        )
        args: list[Any] = [instrument_type]
        if sector:
            sql += " AND sector = ?"
            args.append(sector)
        sql += f" GROUP BY {column} ORDER BY {column}"
        with self._connect() as db:
            return [(str(record[0]), int(record[1])) for record in db.execute(sql, args)]

    def lookups_due(self, website_before: float, growth_before: float) -> list[Lookup]:
        """Return the securities with figures that need their website, growth, or both looked up.

        A website is looked up for stocks, ETFs and funds, growth for every kind. A security is
        due when it was never looked up, or last before the matching cutoff. They come by market
        cap, largest first, with those of no known size last.
        """
        site = f"(type IN {_WEBSITE_TYPES} AND (profiled_at IS NULL OR profiled_at < ?))"
        growth = "(cagr_at IS NULL OR trend IS NULL OR cagr_at < ?)"
        sql = (
            f"SELECT symbol, {site}, {growth}, market_cap_usd IS NOT NULL"  # noqa: S608
            f" FROM instruments WHERE price IS NOT NULL AND ({site} OR {growth})"
            " ORDER BY market_cap_usd IS NULL, market_cap_usd DESC, symbol"
        )
        args = (website_before, growth_before, website_before, growth_before)
        with self._connect() as db:
            return [
                Lookup(
                    symbol=record[0],
                    website=bool(record[1]),
                    growth=bool(record[2]),
                    sized=bool(record[3]),
                )
                for record in db.execute(sql, args)
            ]

    def has_pending_lookups(self) -> bool:
        """Return whether a security with figures never had its website or growth looked up."""
        sql = (
            "SELECT 1 FROM instruments WHERE price IS NOT NULL AND (cagr_at IS NULL OR trend IS NULL OR"  # noqa: S608
            f" (type IN {_WEBSITE_TYPES} AND profiled_at IS NULL)) LIMIT 1"
        )
        with self._connect() as db:
            return db.execute(sql).fetchone() is not None

    def set_website(self, symbol: str, website: str, now: float) -> None:
        """Note that a security's website was looked up, keeping the stored one if there is none."""
        with self._connect() as db:
            db.execute(
                "UPDATE instruments SET website = CASE WHEN ? = '' THEN website ELSE ? END,"
                " profiled_at = ? WHERE symbol = ?",
                (website, website, now, symbol),
            )

    def set_cagr(
        self, symbol: str, cagr: float | None, now: float, trend: Sequence[float] = ()
    ) -> None:
        """Store a security's one-year growth in percent (empty if its history is too short).

        The trend is the closes the growth is drawn from, oldest first; none is stored as empty,
        so a security without history is not looked up again just for its trend.
        """
        with self._connect() as db:
            db.execute(
                "UPDATE instruments SET cagr = ?, cagr_at = ?, trend = ? WHERE symbol = ?",
                (cagr, now, ",".join(f"{value:.6g}" for value in trend), symbol),
            )

    def search(self, text: str, limit: int) -> list[ScreenerRow]:
        """Return the securities whose symbol or name contains the text, best match first."""
        needle = text.strip()
        if not needle:
            return []
        with self._connect() as db:
            records = db.execute(
                f"SELECT {_COLUMNS} FROM instruments"  # noqa: S608 - fixed names
                " WHERE symbol LIKE ? ESCAPE '\\' OR name LIKE ? ESCAPE '\\'"
                " ORDER BY symbol COLLATE NOCASE = ? DESC,"
                " symbol LIKE ? ESCAPE '\\' DESC, market_cap_usd IS NULL, market_cap_usd DESC,"
                " symbol LIMIT ?",
                (
                    _like(needle),
                    _like(needle),
                    needle,
                    _like(needle)[1:],
                    limit,
                ),
            ).fetchall()
        return [_row(record) for record in records]

    def clear(self) -> None:
        """Forget every security and when the last refresh finished, keeping the settings."""
        with self._connect() as db:
            db.execute("DELETE FROM instruments")
            db.execute("DELETE FROM meta WHERE key = 'last_completed'")

    def get_meta(self, key: str) -> str | None:
        """Return a stored setting or timestamp, or ``None`` if it was never set."""
        with self._connect() as db:
            record = db.execute("SELECT value FROM meta WHERE key = ?", (key,)).fetchone()
        return None if record is None else str(record[0])

    def set_meta(self, key: str, value: str) -> None:
        """Store a setting or timestamp."""
        with self._connect() as db:
            db.execute(
                "INSERT INTO meta (key, value) VALUES (?, ?)"
                " ON CONFLICT(key) DO UPDATE SET value = excluded.value",
                (key, value),
            )
