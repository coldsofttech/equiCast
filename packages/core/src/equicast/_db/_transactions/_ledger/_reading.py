"""What the ledger holds."""

from __future__ import annotations

from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from sqlalchemy.orm import Session

    from equicast._db._transactions import _TradeRow
    from equicast._db.models import TransactionTable


class _ReadingPart:
    """What the ledger holds."""

    @staticmethod
    def _pie_names(session: Session, account_id: int) -> dict[int, str]:
        from sqlalchemy import select

        from equicast._db.models import PieTable

        names = session.execute(
            select(PieTable.id, PieTable.name).where(PieTable.account_id == account_id)
        )
        return {pie_id: name for pie_id, name in names}  # noqa: C416 - dict() reads it wrongly

    @staticmethod
    def _user(session: Session, account_id: int) -> int:
        from sqlalchemy import select

        from equicast._db.models import AccountTable

        found = session.scalar(select(AccountTable.user_id).where(AccountTable.id == account_id))
        return int(found or 0)

    @staticmethod
    def _currency(session: Session, account_id: int, ticker: str) -> str:
        from sqlalchemy import select

        from equicast._db.models import HoldingTable

        return (
            session.scalar(
                select(HoldingTable.currency).where(
                    HoldingTable.account_id == account_id, HoldingTable.ticker == ticker
                )
            )
            or ""
        )

    @staticmethod
    def _snapshot(session: Session, row: TransactionTable, action: str, now: str) -> None:
        """Keep the values a trade has now, before it is edited or deleted."""
        from equicast._db.models import TransactionEditTable

        if row.id is None:
            return
        session.add(
            TransactionEditTable(
                transaction_id=row.id,
                action=action,
                changed_at=now,
                trade_date=row.trade_date,
                side=row.side,
                quantity=row.quantity,
                price=row.price,
                fx_rate=row.fx_rate,
            )
        )

    def _openings(
        self,
        session: Session,
        account_id: int,
        ticker: str | None,
        names: dict[int, str],
        seen: set[tuple[str, int]],
        pie_id: int | None = None,
    ) -> list[_TradeRow]:
        """Return a buy for each position (account or pie) that has no recorded trades.

        ``ticker`` limits it to one holding and ``pie_id`` to one pie (``None`` for both).
        """
        from sqlalchemy import select

        from equicast._db._transactions._ledger._opening import _opening
        from equicast._db.models import HoldingTable, PieHoldingTable, PieTable
        from equicast.imports import OPENING_DATE, split_currency

        rows: list[_TradeRow] = []
        held_by = select(HoldingTable).where(HoldingTable.account_id == account_id)
        if ticker is not None:
            held_by = held_by.where(HoldingTable.ticker == ticker)
        holdings = {h.ticker: h for h in session.scalars(held_by)}
        for holding in holdings.values() if pie_id is None else ():
            if holding.quantity > 0 and (holding.ticker, 0) not in seen:
                rate = holding.fx_rate or 1.0
                rows.append(
                    _opening(
                        0,
                        "",
                        holding.ticker,
                        holding.imported_on or OPENING_DATE,
                        holding.quantity,
                        holding.average_price,
                        holding.average_price / rate * split_currency(holding.currency)[1],
                        holding.currency,
                        rate,
                    )
                )
        in_pies = (
            select(PieHoldingTable, PieTable.name)
            .join(PieTable, PieTable.id == PieHoldingTable.pie_id)
            .where(PieTable.account_id == account_id)
        )
        if ticker is not None:
            in_pies = in_pies.where(PieHoldingTable.symbol == ticker)
        if pie_id is not None:
            in_pies = in_pies.where(PieHoldingTable.pie_id == pie_id)
        for held, pie_name in session.execute(in_pies):
            if held.quantity > 0 and (held.symbol, held.pie_id) not in seen:
                matched = holdings.get(held.symbol)
                rows.append(
                    _opening(
                        held.pie_id,
                        pie_name,
                        held.symbol,
                        OPENING_DATE,
                        held.quantity,
                        held.average_price,
                        held.average_price,
                        matched.currency if matched else "",
                        None,
                    )
                )
        return rows
