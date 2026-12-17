"""Screening, searching and finding what is due."""

from __future__ import annotations

from typing import TYPE_CHECKING

from equicast.screener._store._facade._connection import _Connection

if TYPE_CHECKING:
    from collections.abc import Sequence

    from equicast.screener._models import (
        ScreenerPage,
        ScreenerRow,
        ScreenFilter,
        _Lookup,
    )


class _Reads(_Connection):
    """Screening, searching and finding what is due."""

    def rows_for(self, symbols: Sequence[str]) -> dict[str, ScreenerRow]:
        """Return the stored figures of these symbols by symbol; unknown ones are left out."""
        from sqlalchemy import select

        from equicast.screener._db._models import _InstrumentTable as Instrument
        from equicast.screener._store._statements import COLUMNS, _to_row

        wanted = [symbol.upper() for symbol in symbols]
        if not wanted:
            return {}
        with self._connect() as db:
            found: dict[str, ScreenerRow] = {}
            for start in range(0, len(wanted), 500):  # keeps each IN list small
                records = db.execute(
                    select(*COLUMNS).where(Instrument.symbol.in_(wanted[start : start + 500]))
                )
                found.update((row.symbol, row) for row in map(_to_row, records))
            return found

    def charted(self, market_cap_min: float) -> list[ScreenerRow]:
        """Return the stocks of this size or more whose chart is downloaded, each company once."""
        from sqlalchemy import select

        from equicast.screener._db._models import _InstrumentTable as Instrument
        from equicast.screener._store._statements import COLUMNS, _to_row

        query = select(*COLUMNS).where(
            Instrument.type == "EQUITY",
            Instrument.market_cap_usd >= market_cap_min,
            Instrument.chart.is_not(None),
            Instrument.is_primary.is_(True),
        )
        with self._connect() as db:
            return [_to_row(record) for record in db.execute(query)]

    def query(self, criteria: ScreenFilter) -> ScreenerPage:
        """Return a page of the securities with figures that meet the criteria.

        Raises:
            ScreenerInputError: If the type or sort is not one the Screener offers, a range is
                reversed, or the page is out of range.
        """
        from equicast.screener._store._read._query import _query

        with self._connect() as db:
            return _query(db, criteria)

    def search(self, query: str, limit: int) -> list[ScreenerRow]:
        """Return the securities whose symbol or name contains the text, best match first."""
        from equicast.screener._store._read._query import _search

        with self._connect() as db:
            return _search(db, query, limit)

    def _due(self, fresh_before: float, retry_before: float, limit: int | None = None) -> list[str]:
        """Return the symbols to fetch: never fetched first, then the oldest."""
        from equicast.screener._store._read._due import _due

        with self._connect() as db:
            return _due(db, fresh_before, retry_before, limit)

    def _counts(self) -> tuple[int, int]:
        """Return how many securities there are, and how many have figures."""
        from sqlalchemy import func, select

        from equicast.screener._db._models import _InstrumentTable as Instrument

        with self._connect() as db:
            total, ready = db.execute(select(func.count(), func.count(Instrument.price))).one()
        return int(total), int(ready)

    def _currencies(self) -> set[str]:
        """Return the currencies the stored securities are quoted in."""
        from equicast.screener._store._write._currencies import _currencies

        with self._connect() as db:
            return _currencies(db)

    def _unconverted_currencies(self) -> set[str]:
        """Return the currencies of rows that have a market cap but no dollar market cap."""
        from equicast.screener._store._write._currencies import _unconverted_currencies

        with self._connect() as db:
            return _unconverted_currencies(db)

    def _regions(self) -> set[str]:
        """Return the regions the stored securities are in."""
        from equicast.screener._store._read._scope import _regions

        with self._connect() as db:
            return _regions(db)

    def _growth_count(self) -> int:
        """Return how many securities have their one-year growth."""
        from equicast.screener._store._read._scope import _growth_count

        with self._connect() as db:
            return _growth_count(db)

    def _lookups_due(
        self, website_before: float, growth_before: float, growth_years: int = 1
    ) -> list[_Lookup]:
        """Return the securities with figures that need their website, growth, or both looked up."""
        from equicast.screener._store._write._lookups import _lookups_due

        with self._connect() as db:
            return _lookups_due(db, website_before, growth_before, growth_years)

    def _has_pending_lookups(self) -> bool:
        """Return whether a security with figures never had its website or growth looked up."""
        from equicast.screener._store._write._lookups import _has_pending_lookups

        with self._connect() as db:
            return _has_pending_lookups(db)
