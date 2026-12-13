"""Reads what was imported before."""

from __future__ import annotations

from typing import TYPE_CHECKING

from equicast._config import _catalog as catalog

if TYPE_CHECKING:
    from equicast._db._database import Database


_PAGE_LIMIT: int = catalog._section("import_paging", catalog._IMPORTS)["default_limit"]


class _HistoryPart:
    """Reads what was imported before."""

    def __init__(self, database: Database) -> None:
        self._database = database

    def imported_tickers(self, account_id: int, source: str, file_hash: str) -> set[str] | None:
        """Return the upper-case tickers already imported from this file, or ``None`` if none were.

        An empty set means the file was imported before tickers were recorded, so all of it counts
        as imported.
        """
        from sqlalchemy import select

        from equicast._db.models import ImportBatchTable, ImportBatchTickerTable

        with self._database.session() as session:
            batch_id = session.scalar(
                select(ImportBatchTable.id).where(
                    ImportBatchTable.account_id == account_id,
                    ImportBatchTable.source == source,
                    ImportBatchTable.file_hash == file_hash,
                )
            )
            if batch_id is None:
                return None
            return {
                ticker.upper()
                for ticker in session.scalars(
                    select(ImportBatchTickerTable.ticker).where(
                        ImportBatchTickerTable.batch_id == batch_id
                    )
                )
            }

    def runs(
        self,
        user_id: int,
        sort: str = "created_at",
        descending: bool = True,
        limit: int = _PAGE_LIMIT,
        offset: int = 0,
    ) -> tuple[list[dict[str, object]], int]:
        """Return a page of the user's import runs, and how many there are in all.

        ``sort`` is a column of the run: ``created_at``, ``account_id``, ``holdings_count``,
        ``trades_count`` or ``total_value``; the newest run breaks a tie.
        """
        from sqlalchemy import func, select

        from equicast._db.models import ImportRunTable

        columns = {
            "created_at": ImportRunTable.created_at,
            "account_id": ImportRunTable.account_id,
            "holdings_count": ImportRunTable.holdings_count,
            "trades_count": ImportRunTable.trades_count,
            "total_value": ImportRunTable.total_value,
        }
        column = columns.get(sort, ImportRunTable.created_at)
        mine = ImportRunTable.user_id == user_id
        with self._database.session() as session:
            total = session.scalar(select(func.count()).select_from(ImportRunTable).where(mine))
            rows = session.scalars(
                select(ImportRunTable)
                .where(mine)
                .order_by(column.desc() if descending else column.asc(), ImportRunTable.id.desc())
                .limit(limit)
                .offset(offset)
            ).all()
            return [
                {
                    "id": r.id,
                    "account_id": r.account_id,
                    "source": r.source,
                    "created_at": r.created_at,
                    "holdings_count": r.holdings_count,
                    "trades_count": r.trades_count,
                    "total_value": r.total_value,
                }
                for r in rows
            ], total or 0

    def run_holdings(self, user_id: int, run_id: int) -> list[dict[str, object]] | None:
        """Return the holdings a run left, or ``None`` if the user has no such run."""
        from sqlalchemy import select

        from equicast._db.models import ImportRunHoldingTable, ImportRunTable

        with self._database.session() as session:
            owned = session.scalar(
                select(ImportRunTable.id).where(
                    ImportRunTable.id == run_id, ImportRunTable.user_id == user_id
                )
            )
            if owned is None:
                return None
            return [
                {"ticker": h.ticker, "quantity": h.quantity, "average_price": h.average_price}
                for h in session.scalars(
                    select(ImportRunHoldingTable)
                    .where(ImportRunHoldingTable.run_id == run_id)
                    .order_by(ImportRunHoldingTable.ticker)
                )
            ]
