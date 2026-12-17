"""Sync state: what was fetched for each symbol's dataset, and when it is due again."""

from __future__ import annotations

from datetime import UTC, datetime
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from equicast.market._db import _MarketDatabase


def _now() -> str:
    """Return the current time as an ISO 8601 string in UTC, which sorts as text."""
    return datetime.now(UTC).isoformat(timespec="seconds")


class _SyncState:
    """Per symbol and dataset: when it was fetched, its coverage, failures and next due time."""

    def __init__(self, database: _MarketDatabase) -> None:
        self._database = database

    def _states(self, symbols: list[str]) -> dict[tuple[str, str], tuple[str | None, int, str | None]]:
        """Return ``(fetched_at, failures, next_due)`` for each ``(symbol, dataset)`` known."""
        from sqlalchemy import select

        from equicast.market._db._models import _SyncStateTable as T

        found = {}
        with self._database.session() as session:
            for start in range(0, len(symbols), 500):
                rows = session.execute(
                    select(T.symbol, T.dataset, T.fetched_at, T.failures, T.next_due).where(
                        T.symbol.in_(symbols[start : start + 500])
                    )
                )
                found.update({(r[0], r[1]): (r[2], r[3], r[4]) for r in rows})
        return found

    def _coverage(self, symbol: str, dataset: str) -> tuple[str | None, str | None]:
        """Return the ``(oldest, newest)`` date stored for a dataset, or ``(None, None)``."""
        from equicast.market._db._models import _SyncStateTable as T

        with self._database.session() as session:
            row = session.get(T, (symbol, dataset))
            return (row.oldest, row.newest) if row else (None, None)

    def _succeeded(
        self, symbol: str, dataset: str, next_due: str, oldest: str | None = None,
        newest: str | None = None,
    ) -> None:
        """Record a good fetch: clear the failures and say when it is due again."""
        from equicast.market._db._models import _SyncStateTable as T

        with self._database.session() as session:
            row = session.get(T, (symbol, dataset)) or T(symbol=symbol, dataset=dataset)
            row.fetched_at, row.failures, row.next_due = _now(), 0, next_due
            row.oldest = oldest or row.oldest
            row.newest = newest or row.newest
            session.merge(row)
            session.commit()

    def _cap_due(self, dataset: str, latest: str) -> None:
        """Make every ``dataset`` that is due later than ``latest`` due then, so a shorter interval
        takes effect at once."""
        from sqlalchemy import update

        from equicast.market._db._models import _SyncStateTable as T

        with self._database.session() as session:
            session.execute(
                update(T).where(T.dataset == dataset, T.next_due > latest).values(next_due=latest)
            )
            session.commit()

    def _failed(self, symbol: str, dataset: str, next_due: str) -> None:
        """Record a failed fetch: count it and push the next attempt back to ``next_due``."""
        from equicast.market._db._models import _SyncStateTable as T

        with self._database.session() as session:
            row = session.get(T, (symbol, dataset)) or T(symbol=symbol, dataset=dataset, failures=0)
            row.failures, row.next_due = (row.failures or 0) + 1, next_due
            session.merge(row)
            session.commit()
