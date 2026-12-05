"""The Screener's local data: every known security, with the figures last fetched for it.

It lives in its own SQLite file next to the app's database, because everything in it can be
fetched again: deleting the file only means the next refresh starts from scratch.
"""

from __future__ import annotations

from contextlib import contextmanager
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from collections.abc import Generator, Iterable, Sequence
    from pathlib import Path

    from equicast_market import Snapshot
    from sqlalchemy.orm import Session

    from equicast_screener.db import ScreenerDatabase
    from equicast_screener.models import (
        Listing,
        Lookup,
        Scope,
        ScopeImpact,
        ScopeOptions,
        ScreenerPage,
        ScreenerRow,
        ScreenFilter,
    )


class ScreenerStore:
    """Read and write the Screener's securities."""

    def __init__(self, path: Path) -> None:
        import threading

        self._path = path
        self._database: ScreenerDatabase | None = None
        self._lock = threading.Lock()
        self._recreated = False
        self._generation = 0

    @contextmanager
    def _connect(self) -> Generator[Session]:
        from sqlalchemy.exc import SQLAlchemyError

        from equicast_screener.errors import ScreenerDatabaseError
        from equicast_screener.logs import logger

        with self._lock:
            database = self._open()
        with database.session() as session:
            try:
                yield session
                session.commit()
            except SQLAlchemyError as exc:
                logger.exception("cache.db operation failed (%s)", self._path)
                raise ScreenerDatabaseError(f"the Screener's data failed: {exc}") from exc

    def _open(self) -> ScreenerDatabase:
        """Return the database, made afresh if its file was deleted (the lock is held)."""
        from equicast_screener.db import ScreenerDatabase

        if self._database is None:
            self._database = ScreenerDatabase(self._path)
        elif self._database.ensure():
            self._recreated = True
            self._generation += 1
        return self._database

    @property
    def generation(self) -> int:
        """How many times the file has been found deleted and made afresh."""
        return self._generation

    def ensure(self) -> None:
        """Make the file afresh now if it was deleted, so ``generation`` is up to date."""
        with self._lock:
            self._open()

    def take_recreated(self) -> bool:
        """Return whether the file was found deleted and made afresh since this was last asked."""
        with self._lock:
            recreated, self._recreated = self._recreated, False
        return recreated

    def sync_listings(self, listings: Iterable[Listing]) -> int:
        """Make the stored securities match the listings; return how many there are."""
        from equicast_screener.store.write.listings import sync_listings

        with self._connect() as db:
            return sync_listings(db, listings)

    def due(self, fresh_before: float, retry_before: float, limit: int | None = None) -> list[str]:
        """Return the symbols to fetch: never fetched first, then the oldest."""
        from equicast_screener.store.read.due import due

        with self._connect() as db:
            return due(db, fresh_before, retry_before, limit)

    def apply(
        self,
        requested: list[str],
        found: list[Snapshot],
        rates: dict[str, float],
        now: float,
        fundamentals_before: float | None = None,
        identity_before: float | None = None,
    ) -> None:
        """Store the figures for the symbols found and note the others as unknown."""
        from equicast_screener.store.write.figures import apply

        with self._connect() as db:
            apply(db, requested, found, rates, now, fundamentals_before, identity_before)

    def mark_primary(self, rates: dict[str, float]) -> int:
        """Mark each stock listed on several exchanges as main or a copy; return the copies.

        A company's copies are hidden from a screen unless it asks for them (see
        ``equicast_screener.duplicates``).
        """
        from equicast_screener.store.write.primary import mark_primary

        with self._connect() as db:
            return mark_primary(db, rates)

    def currencies(self) -> set[str]:
        """Return the currencies the stored securities are quoted in."""
        from equicast_screener.store.write.currencies import currencies

        with self._connect() as db:
            return currencies(db)

    def convert_missing(self, rates: dict[str, float]) -> None:
        """Fill in the dollar market cap of rows that have a market cap but no rate yet."""
        from equicast_screener.store.write.currencies import convert_missing

        with self._connect() as db:
            convert_missing(db, rates)

    def unconverted_currencies(self) -> set[str]:
        """Return the currencies of rows that have a market cap but no dollar market cap."""
        from equicast_screener.store.write.currencies import unconverted_currencies

        with self._connect() as db:
            return unconverted_currencies(db)

    def counts(self) -> tuple[int, int]:
        """Return how many securities there are, and how many have figures."""
        from sqlalchemy import func, select

        from equicast_screener.db.models import InstrumentTable as Instrument

        with self._connect() as db:
            total, ready = db.execute(select(func.count(), func.count(Instrument.price))).one()
        return int(total), int(ready)

    def query(self, criteria: ScreenFilter) -> ScreenerPage:
        """Return a page of the securities with figures that meet the criteria.

        Raises:
            ScreenerInputError: If the type or sort is not one the Screener offers, a range is
                reversed, or the page is out of range.
        """
        from equicast_screener.store.read.query import query

        with self._connect() as db:
            return query(db, criteria)

    def exchanges(self, instrument_type: str, region: str | None = None) -> list[tuple[str, int]]:
        """Return the exchanges of a type's securities with figures and how many each has."""
        from equicast_screener.store.read.groups import exchanges

        with self._connect() as db:
            return exchanges(db, instrument_type, region)

    def sectors(self, instrument_type: str) -> list[tuple[str, int]]:
        """Return the sectors of a type's securities with figures and how many each has."""
        from equicast_screener.store.read.groups import sectors

        with self._connect() as db:
            return sectors(db, instrument_type)

    def families(self, instrument_type: str) -> list[tuple[str, int]]:
        """Return the fund families of a type's securities with figures and how many each has."""
        from equicast_screener.store.read.groups import families

        with self._connect() as db:
            return families(db, instrument_type)

    def categories(self, instrument_type: str) -> list[tuple[str, int]]:
        """Return the fund categories of a type's securities with figures and how many each has."""
        from equicast_screener.store.read.groups import categories

        with self._connect() as db:
            return categories(db, instrument_type)

    def industries(self, instrument_type: str, sector: str | None = None) -> list[tuple[str, int]]:
        """Return the industries of a type's securities, in one sector when given."""
        from equicast_screener.store.read.groups import industries

        with self._connect() as db:
            return industries(db, instrument_type, sector)

    def scope_symbols(self, scope: Scope, *, ready_only: bool = False) -> set[str] | None:
        """Return the symbols a scope covers, or ``None`` when it covers every security.

        Raises:
            InvalidScopeError: If a rule has a field the Screener does not offer or no values.
        """
        from equicast_screener.store.read.scope import scope_symbols
        from equicast_screener.store.rules.validation import validate_scope

        validate_scope(scope)
        with self._connect() as db:
            return scope_symbols(db, scope, ready_only=ready_only)

    def scope_impact(self, scope: Scope) -> ScopeImpact:
        """Return how many securities a scope covers and how many of those are still to look up.

        Raises:
            InvalidScopeError: If a rule has a field the Screener does not offer or no values.
        """
        from equicast_screener.store.read.scope import impact
        from equicast_screener.store.rules.validation import validate_scope

        validate_scope(scope)
        with self._connect() as db:
            return impact(db, scope)

    def scope_options(self) -> ScopeOptions:
        """Return what each scope rule can be set to, with how many securities have it."""
        from equicast_screener.store.read.scope import options

        with self._connect() as db:
            return options(db)

    def regions(self) -> set[str]:
        """Return the regions the stored securities are in."""
        from equicast_screener.store.read.scope import regions

        with self._connect() as db:
            return regions(db)

    def growth_count(self) -> int:
        """Return how many securities have their one-year growth."""
        from equicast_screener.store.read.scope import growth_count

        with self._connect() as db:
            return growth_count(db)

    def lookups_due(
        self, website_before: float, growth_before: float, growth_years: int = 1
    ) -> list[Lookup]:
        """Return the securities with figures that need their website, growth, or both looked up."""
        from equicast_screener.store.write.lookups import lookups_due

        with self._connect() as db:
            return lookups_due(db, website_before, growth_before, growth_years)

    def has_pending_lookups(self) -> bool:
        """Return whether a security with figures never had its website or growth looked up."""
        from equicast_screener.store.write.lookups import has_pending_lookups

        with self._connect() as db:
            return has_pending_lookups(db)

    def set_website(self, symbol: str, website: str, now: float) -> None:
        """Note that a security's website was looked up, keeping the stored one if there is none."""
        from equicast_screener.store.write.lookups import set_website

        with self._connect() as db:
            set_website(db, symbol, website, now)

    def set_fund_facts(
        self,
        symbol: str,
        family: str,
        category: str,
        expense_ratio: float | None,
        inception: float | None,
        now: float,
        beta: float | None = None,
    ) -> None:
        """Store what a security says about itself and its beta, and note that it was looked up."""
        from equicast_screener.store.write.lookups import set_fund_facts

        with self._connect() as db:
            set_fund_facts(db, symbol, family, category, expense_ratio, inception, now, beta)

    def set_cagr(
        self,
        symbol: str,
        cagr: float | None,
        now: float,
        trend: Sequence[float] = (),
        years: int = 1,
        volatility: float | None = None,
    ) -> None:
        """Store a security's yearly growth in percent over ``years`` and the closes it is from.

        ``volatility`` is the percent a year over the last year.
        """
        from equicast_screener.store.write.lookups import set_cagr

        with self._connect() as db:
            set_cagr(db, symbol, cagr, now, trend, years, volatility)

    def shorten_growth(self, years: int) -> None:
        """Cut the growth and chart of securities that reach back further than ``years`` years."""
        from equicast_screener.store.write.lookups import shorten_growth

        with self._connect() as db:
            shorten_growth(db, years)

    def search(self, query: str, limit: int) -> list[ScreenerRow]:
        """Return the securities whose symbol or name contains the text, best match first."""
        from equicast_screener.store.read.query import search

        with self._connect() as db:
            return search(db, query, limit)

    def clear(self) -> None:
        """Forget every security and when the last refresh finished, keeping the settings."""
        from equicast_screener.store.meta import clear

        with self._connect() as db:
            clear(db)
        # The rows are gone once committed; now the file can shrink.
        self._reclaim()

    def checkpoint(self) -> None:
        """Empty the write-ahead log into the database file; nothing happens if it is not open.

        Called when a refresh ends and when the app closes. A failure is only logged: it does not
        lose data, the log is just left to SQLite.
        """
        self._maintain("checkpoint")

    def _reclaim(self) -> None:
        self._maintain("reclaim")

    def _maintain(self, action: str) -> None:
        from sqlalchemy.exc import SQLAlchemyError

        from equicast_screener.logs import logger

        database = self._database
        if database is None or not self._path.exists():
            return  # never opened, or deleted: do not make an empty file just to tidy it
        try:
            getattr(database, action)()
        except SQLAlchemyError:
            logger.warning("cache.db %s failed (%s)", action, self._path, exc_info=True)

    def get_meta(self, key: str) -> str | None:
        """Return a stored setting or timestamp, or ``None`` if it was never set."""
        from equicast_screener.store.meta import get_meta

        with self._connect() as db:
            return get_meta(db, key)

    def set_meta(self, key: str, value: str) -> None:
        """Store a setting or timestamp."""
        from equicast_screener.store.meta import set_meta

        with self._connect() as db:
            set_meta(db, key, value)
