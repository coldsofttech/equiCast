"""Helpers that keep a holding in step with its trades, for ``TransactionRepository``."""

from __future__ import annotations

from typing import TYPE_CHECKING

from equicast._db._transactions._ledger._reading import _ReadingPart

if TYPE_CHECKING:
    from sqlalchemy.orm import Session

    from equicast._db.models import TransactionTable


_EPSILON = 1e-8


class _TransactionLedger(_ReadingPart):
    """Replay a holding's live trades and write the result back to the holding."""

    def _open_opening(
        self, session: Session, account_id: int, ticker: str, pie_id: int
    ) -> TransactionTable | None:
        """Record a position's opening balance as a trade, so it can be changed or deleted."""
        from equicast._db.models import TransactionTable
        from equicast.imports import OPENING_DATE
        from equicast.imports._types import _OPENING_KEY

        names = self._pie_names(session, account_id)
        openings = self._openings(session, account_id, ticker, names, set())
        opening = next((r for r in openings if r.pie_id == pie_id), None)
        if opening is None:
            return None
        row = TransactionTable(
            user_id=self._user(session, account_id),
            account_id=account_id,
            pie_id=pie_id,
            ticker=ticker,
            trade_date=OPENING_DATE,
            side="BUY",
            quantity=opening.quantity,
            price=opening.price,
            currency=opening.currency,
            fx_rate=opening.fx_rate,
            cost_price=opening.cost_price,
            dedup_key=f"{f'pie{pie_id}:' if pie_id else ''}{_OPENING_KEY}",
        )
        session.add(row)
        session.flush()
        return row

    def _keep_opening(self, session: Session, account_id: int, ticker: str, pie_id: int) -> None:
        """Record a position's opening balance before its first trade, so it is not lost."""
        from sqlalchemy import select

        from equicast._db.models import TransactionTable

        recorded = session.scalar(
            select(TransactionTable.id)
            .where(
                TransactionTable.account_id == account_id,
                TransactionTable.ticker == ticker,
                TransactionTable.pie_id == pie_id,
            )
            .limit(1)
        )
        if recorded is None:
            self._open_opening(session, account_id, ticker, pie_id)

    def _move(self, session: Session, row: TransactionTable, pie_id: int) -> None:
        """Move a trade to a pie, or to the account itself when ``pie_id`` is 0."""
        import uuid

        from sqlalchemy import select

        from equicast._db.models import TransactionTable
        from equicast.imports._types import _OPENING_KEY

        self._keep_opening(session, row.account_id, row.ticker, pie_id)
        key = row.dedup_key.split(":", 1)[1] if row.pie_id else row.dedup_key
        prefix = f"pie{pie_id}:" if pie_id else ""
        taken = session.scalar(
            select(TransactionTable.id)
            .where(
                TransactionTable.account_id == row.account_id,
                TransactionTable.dedup_key == f"{prefix}{key}",
            )
            .limit(1)
        )
        # A position has one opening balance, so a moved one becomes an ordinary trade.
        if key == _OPENING_KEY or taken is not None:
            key = f"manual:{uuid.uuid4().hex}"
        row.dedup_key, row.pie_id = f"{prefix}{key}", pie_id
        session.flush()

    @staticmethod
    def _recompute(session: Session, account_id: int, ticker: str, pie_id: int) -> None:
        """Rebuild a position's quantity and average price from its live trades.

        Raises:
            ValidationError: If a sell, on its date, is larger than the shares held then.
        """
        from sqlalchemy import select

        from equicast._db.models import HoldingTable, PieHoldingTable, PieTable, TransactionTable
        from equicast.errors import ValidationError

        quantity = average = 0.0
        currency = ""
        for t in session.scalars(
            select(TransactionTable)
            .where(
                TransactionTable.account_id == account_id,
                TransactionTable.ticker == ticker,
                TransactionTable.pie_id == pie_id,
                TransactionTable.deleted_at.is_(None),
            )
            .order_by(TransactionTable.trade_date, TransactionTable.id)
        ):
            cost = t.price if t.cost_price is None else t.cost_price
            currency = t.currency or currency
            if t.side == "BUY":
                average = (quantity * average + t.quantity * cost) / (quantity + t.quantity)
                quantity += t.quantity
            elif t.quantity - quantity > _EPSILON:
                raise ValidationError(
                    f"sells {t.quantity:g} but only {quantity:g} held on {t.trade_date}"
                )
            else:
                quantity = max(quantity - t.quantity, 0.0)
        quantity = round(quantity, 8)
        if pie_id == 0:
            holding = session.scalar(
                select(HoldingTable).where(
                    HoldingTable.account_id == account_id, HoldingTable.ticker == ticker
                )
            )
            if holding is not None:
                holding.quantity, holding.average_price = quantity, average
            elif quantity > 0:
                # Without a holding the trades would be kept but counted nowhere.
                session.add(
                    HoldingTable(
                        account_id=account_id,
                        ticker=ticker,
                        quantity=quantity,
                        average_price=average,
                        currency=currency,
                    )
                )
            return
        pie_holding = session.scalar(
            select(PieHoldingTable)
            .join(PieTable, PieTable.id == PieHoldingTable.pie_id)
            .where(PieHoldingTable.pie_id == pie_id, PieHoldingTable.symbol == ticker)
        )
        if pie_holding is None:
            session.add(
                PieHoldingTable(
                    pie_id=pie_id,
                    symbol=ticker,
                    quantity=quantity,
                    average_price=average,
                    target_pct=0.0,
                )
            )
        else:
            pie_holding.quantity, pie_holding.average_price = quantity, average
