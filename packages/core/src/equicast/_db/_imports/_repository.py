"""Reads and writes for importing positions into an account."""

from __future__ import annotations

from typing import TYPE_CHECKING

from equicast._db._imports._history import _HistoryPart

if TYPE_CHECKING:
    from collections.abc import Iterable, Mapping

    from equicast.imports import LedgerEntry, TradePlan


class ImportRepository(_HistoryPart):
    """Record imported files and write the positions they produce."""

    def run_trades(self, user_id: int, run_id: int) -> list[dict[str, object]] | None:
        """Return the trades a run added, oldest first, or ``None`` if the user has no such run."""
        from sqlalchemy import select

        from equicast._db.models import ImportRunTable, TransactionTable

        with self._database.session() as session:
            owned = session.scalar(
                select(ImportRunTable.id).where(
                    ImportRunTable.id == run_id, ImportRunTable.user_id == user_id
                )
            )
            if owned is None:
                return None
            return [
                {
                    "ticker": t.ticker,
                    "trade_date": t.trade_date,
                    "side": t.side,
                    "quantity": t.quantity,
                    "price": t.price,
                    "currency": t.currency,
                    "fx_rate": t.fx_rate,
                    "fx_rate_date": t.fx_rate_date,
                    "sdrt": t.sdrt,
                    "fx_fee": t.fx_fee,
                    "cost_price": t.cost_price,
                    "pie_id": t.pie_id,
                }
                for t in session.scalars(
                    select(TransactionTable)
                    .where(TransactionTable.run_id == run_id, TransactionTable.deleted_at.is_(None))
                    .order_by(TransactionTable.trade_date, TransactionTable.id)
                )
            ]

    def ledger(self, account_id: int, pie_id: int = 0) -> dict[str, list[LedgerEntry]]:
        """Return the trades recorded for the account (or one of its pies), by upper-case ticker."""
        from sqlalchemy import select

        from equicast._db.models import TransactionTable
        from equicast.imports import LedgerEntry

        entries: dict[str, list[LedgerEntry]] = {}
        with self._database.session() as session:
            for row in session.scalars(
                select(TransactionTable)
                .where(
                    TransactionTable.account_id == account_id,
                    TransactionTable.pie_id == pie_id,
                    TransactionTable.deleted_at.is_(None),
                )
                .order_by(TransactionTable.id)
            ):
                entries.setdefault(row.ticker.upper(), []).append(
                    LedgerEntry(
                        row.trade_date,
                        row.side,
                        row.quantity,
                        row.price if row.cost_price is None else row.cost_price,
                    )
                )
        return entries

    def known_trades(self, account_id: int, pie_id: int = 0) -> list[tuple[str, str]]:
        """Return the ``(ticker, dedup_key)`` of every trade recorded for the account or a pie."""
        from sqlalchemy import select

        from equicast._db._imports._writes import _pie_prefix
        from equicast._db.models import TransactionTable

        with self._database.session() as session:
            return [
                (ticker, key.removeprefix(_pie_prefix(pie_id)))
                for ticker, key in session.execute(
                    select(TransactionTable.ticker, TransactionTable.dedup_key).where(
                        TransactionTable.account_id == account_id,
                        TransactionTable.pie_id == pie_id,
                    )
                )
            ]

    def apply(
        self,
        user_id: int,
        account_id: int,
        source: str,
        file_hash: str,
        row_count: int,
        positions: Iterable[tuple[str, float, float]],
        details: Mapping[str, tuple[str, str, str, str]] | None = None,
        trades: TradePlan | None = None,
        file_tickers: Iterable[str] = (),
        mapping_source: str = "",
        mappings: Iterable[tuple[str, str, str, str, str]] = (),
        currencies: Mapping[str, str] | None = None,
        pie_positions: Iterable[tuple[int, str, float, float]] = (),
        pie_trades: Mapping[int, TradePlan] | None = None,
        fx_rates: Mapping[str, float] | None = None,
    ) -> None:
        """Set each ticker's quantity and average price and record the file, all or nothing.

        A ticker the account does not hold yet is created with its quantity and price, and with the
        ``(name, exchange, instrument_type, website)`` in ``details`` if there is any. With a trade
        plan, its opening balances and trades are recorded in the ledger in the same transaction.

        The file is recorded once per account, with ``file_tickers`` (the tickers as the file gives
        them) that this call imported, so the rest can be imported from it later. ``mappings`` are
        saved under ``mapping_source`` in the same transaction, so a failed import saves none.
        ``currencies`` gives a ticker its instrument's currency; a holding that already has one
        keeps it. ``fx_rates`` gives a ticker the rate applied to its price, saved with the holding.

        ``pie_positions`` are ``(pie_id, symbol, quantity, average_price)`` set the same way in
        pies; a symbol new to a pie starts with a 0% target. ``pie_trades`` are the ledger entries
        of each pie, recorded in the same transaction.

        Raises:
            DuplicateImportError: If any of ``file_tickers`` was already imported from the file.
        """
        from datetime import UTC, datetime

        from equicast._db._imports import _writes as writes
        from equicast._db._ticker_mappings import _add_mappings
        from equicast.imports import PROVIDERS

        imported_on = (
            datetime.now(UTC).date().isoformat() if PROVIDERS[source].kind != "trades" else ""
        )
        positions = list(positions)
        plans = dict(pie_trades or {})
        if trades is not None:
            plans[0] = trades
        with self._database.session() as session:
            writes._save_holdings(
                session, account_id, positions, details, currencies, fx_rates, imported_on
            )
            batch = writes._record_batch(
                session, user_id, account_id, source, file_hash, row_count, file_tickers
            )
            run = writes._record_run(
                session, user_id, account_id, batch.id, source, positions, plans
            )
            writes._save_pie_holdings(session, pie_positions)
            writes._save_ledger(session, user_id, account_id, batch.id, run.id, plans)
            _add_mappings(session, user_id, mapping_source, mappings)
            session.commit()
