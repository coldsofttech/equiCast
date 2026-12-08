"""Storing listings, figures and lookups."""

from __future__ import annotations

from typing import TYPE_CHECKING

from equicast_screener._store._facade._connection import _Connection

if TYPE_CHECKING:
    from collections.abc import Iterable, Sequence

    from equicast_market import Snapshot

    from equicast_screener._models import (
        Listing,
    )


class _Writes(_Connection):
    """Storing listings, figures and lookups."""

    def _sync_listings(self, listings: Iterable[Listing]) -> int:
        """Make the stored securities match the listings; return how many there are."""
        from equicast_screener._store._write._listings import _sync_listings

        with self._connect() as db:
            return _sync_listings(db, listings)

    def _apply(
        self,
        requested: list[str],
        found: list[Snapshot],
        rates: dict[str, float],
        now: float,
        fundamentals_before: float | None = None,
        identity_before: float | None = None,
    ) -> None:
        """Store the figures for the symbols found and note the others as unknown."""
        from equicast_screener._store._write._figures import _apply

        with self._connect() as db:
            _apply(db, requested, found, rates, now, fundamentals_before, identity_before)

    def _mark_primary(self, rates: dict[str, float]) -> int:
        """Mark each stock listed on several exchanges as main or a copy; return the copies.

        A company's copies are hidden from a screen unless it asks for them (see
        ``equicast_screener._duplicates``).
        """
        from equicast_screener._store._write._primary import _mark_primary

        with self._connect() as db:
            return _mark_primary(db, rates)

    def _convert_missing(self, rates: dict[str, float]) -> None:
        """Fill in the dollar market cap of rows that have a market cap but no rate yet."""
        from equicast_screener._store._write._currencies import _convert_missing

        with self._connect() as db:
            _convert_missing(db, rates)

    def _set_website(self, symbol: str, website: str, now: float) -> None:
        """Note that a security's website was looked up, keeping the stored one if there is none."""
        from equicast_screener._store._write._lookups import _set_website

        with self._connect() as db:
            _set_website(db, symbol, website, now)

    def _set_fund_facts(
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
        from equicast_screener._store._write._lookups import _set_fund_facts

        with self._connect() as db:
            _set_fund_facts(db, symbol, family, category, expense_ratio, inception, now, beta)

    def _set_cagr(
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
        from equicast_screener._store._write._lookups import _set_cagr

        with self._connect() as db:
            _set_cagr(db, symbol, cagr, now, trend, years, volatility)

    def _shorten_growth(self, years: int) -> None:
        """Cut the growth and chart of securities that reach back further than ``years`` years."""
        from equicast_screener._store._write._lookups import _shorten_growth

        with self._connect() as db:
            _shorten_growth(db, years)
