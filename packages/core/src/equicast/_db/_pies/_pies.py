"""Adds, finds and moves pies."""

from __future__ import annotations

from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from equicast._db._database import Database
    from equicast._db._pies._rows import PieHoldingRow, PieRow


class _PiesPart:
    """Adds, finds and moves pies."""

    def __init__(self, database: Database) -> None:
        self._database = database

    def add(self, account_id: int, name: str, description: str, icon: str | None) -> PieRow:
        """Insert a pie and return the stored row.

        Raises:
            PieExistsError: If the account already has a pie with this name.
        """
        from sqlalchemy.exc import IntegrityError

        from equicast._db._pies._rows import _row
        from equicast._db.models import PieTable
        from equicast.errors import PieExistsError

        pie = PieTable(account_id=account_id, name=name, description=description, icon=icon)
        with self._database.session() as session:
            session.add(pie)
            try:
                session.flush()
            except IntegrityError:
                raise PieExistsError("this account already has a pie with this name") from None
            return _row(pie)

    def for_account(self, account_id: int) -> list[PieRow]:
        """Return the account's pies, oldest first."""
        from sqlalchemy import select

        from equicast._db._pies._rows import _row
        from equicast._db.models import PieTable

        with self._database.session() as session:
            pies = session.scalars(
                select(PieTable).where(PieTable.account_id == account_id).order_by(PieTable.id)
            )
            return [_row(pie) for pie in pies]

    def find(self, account_id: int, pie_id: int) -> PieRow | None:
        """Return the account's pie with this id, or ``None``."""
        from sqlalchemy import select

        from equicast._db._pies._rows import _row
        from equicast._db.models import PieTable

        with self._database.session() as session:
            pie = session.scalar(
                select(PieTable).where(PieTable.account_id == account_id, PieTable.id == pie_id)
            )
            return None if pie is None else _row(pie)

    def holdings(self, pie_id: int) -> list[PieHoldingRow]:
        """Return the pie's holdings, oldest first."""
        from sqlalchemy import select

        from equicast._db._pies._rows import _holding_row
        from equicast._db.models import PieHoldingTable

        with self._database.session() as session:
            rows = session.scalars(
                select(PieHoldingTable)
                .where(PieHoldingTable.pie_id == pie_id)
                .order_by(PieHoldingTable.id)
            )
            return [_holding_row(row) for row in rows]

    def holdings_by_pie(self, account_id: int) -> dict[int, list[PieHoldingRow]]:
        """Return the holdings of every pie of the account in one query, oldest first."""
        from sqlalchemy import select

        from equicast._db._pies._rows import _holding_row
        from equicast._db.models import PieHoldingTable, PieTable

        found: dict[int, list[PieHoldingRow]] = {}
        with self._database.session() as session:
            rows = session.scalars(
                select(PieHoldingTable)
                .join(PieTable, PieTable.id == PieHoldingTable.pie_id)
                .where(PieTable.account_id == account_id)
                .order_by(PieHoldingTable.id)
            )
            for row in rows:
                found.setdefault(row.pie_id, []).append(_holding_row(row))
        return found

    def move(
        self, account_id: int, pie_id: int, symbol: str, percent: float, *, into_pie: bool
    ) -> list[PieHoldingRow]:
        """Move a share of a symbol's quantity between the account and the pie, all or nothing.

        ``percent`` is of the quantity the source holds now; the price moves with it, and joins the
        destination's average. A symbol new to the pie starts with a 0% target. Returns the pie's
        holdings.

        Raises:
            UnknownHoldingError: If the source does not hold the symbol.
            ValidationError: If the source has no quantity to move.
        """
        from sqlalchemy import select

        from equicast._db._transactions._ledger._ledger import _TransactionLedger
        from equicast._db._transactions._ledger._shift import _shift_trades
        from equicast._db.models import HoldingTable, PieHoldingTable
        from equicast.errors import UnknownHoldingError, ValidationError

        with self._database.session() as session:
            held = session.scalar(
                select(HoldingTable).where(
                    HoldingTable.account_id == account_id, HoldingTable.ticker == symbol
                )
            )
            in_pie = session.scalar(
                select(PieHoldingTable).where(
                    PieHoldingTable.pie_id == pie_id, PieHoldingTable.symbol == symbol
                )
            )
            source, target = (held, in_pie) if into_pie else (in_pie, held)
            if source is None:
                where = "the account" if into_pie else "the pie"
                raise UnknownHoldingError(f"{symbol} is not held in {where}")
            quantity = source.quantity
            share = round(quantity * percent / 100, 8)
            moved = quantity if percent >= 100 else min(quantity, share)
            if moved <= 0:
                raise ValidationError(f"there is no {symbol} quantity to move")
            # The trades move with the quantity, so each position keeps its real rows.
            ledger = _TransactionLedger()
            shifted = _shift_trades(
                ledger, session, account_id, symbol, pie_id, into_pie, moved / quantity
            )
            if target is None:
                target = (
                    PieHoldingTable(
                        pie_id=pie_id,
                        symbol=symbol,
                        target_pct=0.0,
                        quantity=0.0,
                        average_price=0.0,
                    )
                    if into_pie
                    else HoldingTable(
                        account_id=account_id, ticker=symbol, quantity=0.0, average_price=0.0
                    )
                )
                session.add(target)
            if shifted:
                kept = source.average_price
                ledger._recompute(session, account_id, symbol, 0)
                ledger._recompute(session, account_id, symbol, pie_id)
                if source.quantity == 0:
                    source.average_price = kept  # an emptied holding keeps its last average
                session.flush()
            else:
                total = target.quantity + moved
                target.average_price = (
                    target.quantity * target.average_price + moved * source.average_price
                ) / total
                target.quantity = total
                source.quantity = 0.0 if percent >= 100 else quantity - moved
        return self.holdings(pie_id)
