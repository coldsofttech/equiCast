"""Reads and writes of the ``pies`` table."""

from __future__ import annotations

from typing import TYPE_CHECKING, NamedTuple

if TYPE_CHECKING:
    from equicast.db.database import Database
    from equicast.db.models import PieHoldingTable, PieTable


class PieRow(NamedTuple):
    """A ``pies`` row."""

    id: int
    account_id: int
    name: str
    description: str
    icon: str | None


class PieHoldingRow(NamedTuple):
    """A ``pie_holdings`` row."""

    id: int
    pie_id: int
    symbol: str
    quantity: float
    average_price: float
    target_pct: float


def _row(pie: PieTable) -> PieRow:
    return PieRow(pie.id, pie.account_id, pie.name, pie.description, pie.icon)


def _holding_row(holding: PieHoldingTable) -> PieHoldingRow:
    return PieHoldingRow(
        holding.id,
        holding.pie_id,
        holding.symbol,
        holding.quantity,
        holding.average_price,
        holding.target_pct,
    )


class PieRepository:
    """Store and look up the pies of an account."""

    def __init__(self, database: Database) -> None:
        self._database = database

    def add(self, account_id: int, name: str, description: str, icon: str | None) -> PieRow:
        """Insert a pie and return the stored row.

        Raises:
            PieExistsError: If the account already has a pie with this name.
        """
        from sqlalchemy.exc import IntegrityError

        from equicast.db.models import PieTable
        from equicast.errors import PieExistsError

        pie = PieTable(account_id=account_id, name=name, description=description, icon=icon)
        with self._database.session() as session:
            session.add(pie)
            try:
                session.commit()
            except IntegrityError:
                raise PieExistsError("this account already has a pie with this name") from None
            return _row(pie)

    def for_account(self, account_id: int) -> list[PieRow]:
        """Return the account's pies, oldest first."""
        from sqlalchemy import select

        from equicast.db.models import PieTable

        with self._database.session() as session:
            pies = session.scalars(
                select(PieTable).where(PieTable.account_id == account_id).order_by(PieTable.id)
            )
            return [_row(pie) for pie in pies]

    def find(self, account_id: int, pie_id: int) -> PieRow | None:
        """Return the account's pie with this id, or ``None``."""
        from sqlalchemy import select

        from equicast.db.models import PieTable

        with self._database.session() as session:
            pie = session.scalar(
                select(PieTable).where(PieTable.account_id == account_id, PieTable.id == pie_id)
            )
            return None if pie is None else _row(pie)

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

        from equicast.db.models import HoldingTable, PieHoldingTable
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
            total = target.quantity + moved
            target.average_price = (
                target.quantity * target.average_price + moved * source.average_price
            ) / total
            target.quantity = total
            source.quantity = 0.0 if percent >= 100 else quantity - moved
            session.commit()
        return self.holdings(pie_id)

    def update(
        self, account_id: int, pie_id: int, name: str, description: str, icon: str | None
    ) -> PieRow | None:
        """Store new details for the account's pie and return the row, or ``None`` if unknown.

        Raises:
            PieExistsError: If the account already has another pie with this name.
        """
        from sqlalchemy import select
        from sqlalchemy.exc import IntegrityError

        from equicast.db.models import PieTable
        from equicast.errors import PieExistsError

        with self._database.session() as session:
            pie = session.scalar(
                select(PieTable).where(PieTable.account_id == account_id, PieTable.id == pie_id)
            )
            if pie is None:
                return None
            pie.name, pie.description, pie.icon = name, description, icon
            try:
                session.commit()
            except IntegrityError:
                raise PieExistsError("this account already has a pie with this name") from None
            return _row(pie)

    def has_quantity(self, pie_id: int) -> bool:
        """Return whether any holding in the pie still has a quantity."""
        from sqlalchemy import select

        from equicast.db.models import PieHoldingTable

        with self._database.session() as session:
            found = session.scalar(
                select(PieHoldingTable.id)
                .where(PieHoldingTable.pie_id == pie_id, PieHoldingTable.quantity > 0)
                .limit(1)
            )
            return found is not None

    def delete(self, pie_id: int) -> None:
        """Remove a pie and its holdings."""
        from sqlalchemy import delete

        from equicast.db.models import PieHoldingTable, PieTable

        with self._database.session() as session:
            session.execute(delete(PieHoldingTable).where(PieHoldingTable.pie_id == pie_id))
            session.execute(delete(PieTable).where(PieTable.id == pie_id))
            session.commit()

    def holdings(self, pie_id: int) -> list[PieHoldingRow]:
        """Return the pie's holdings, oldest first."""
        from sqlalchemy import select

        from equicast.db.models import PieHoldingTable

        with self._database.session() as session:
            rows = session.scalars(
                select(PieHoldingTable)
                .where(PieHoldingTable.pie_id == pie_id)
                .order_by(PieHoldingTable.id)
            )
            return [_holding_row(row) for row in rows]

    def replace_allocations(
        self, pie_id: int, allocations: list[tuple[str, float]]
    ) -> list[PieHoldingRow]:
        """Store the pie's allocations as one set, all or nothing, and return its holdings.

        A symbol already in the pie keeps its quantity and price; a new one starts at zero. A
        symbol left out is removed.

        Raises:
            PieHoldingInUseError: If a symbol left out still has a quantity.
        """
        from sqlalchemy import select

        from equicast.db.models import PieHoldingTable
        from equicast.errors import PieHoldingInUseError

        wanted = {symbol.casefold(): (symbol, pct) for symbol, pct in allocations}
        with self._database.session() as session:
            existing = list(
                session.scalars(
                    select(PieHoldingTable)
                    .where(PieHoldingTable.pie_id == pie_id)
                    .order_by(PieHoldingTable.id)
                )
            )
            for holding in existing:
                if holding.symbol.casefold() in wanted:
                    continue
                if holding.quantity > 0:
                    raise PieHoldingInUseError(
                        f"{holding.symbol} still has a quantity; export it before removing it"
                    )
                session.delete(holding)
            kept = {holding.symbol.casefold(): holding for holding in existing}
            for key, (symbol, pct) in wanted.items():
                current = kept.get(key)
                if current is None:
                    session.add(PieHoldingTable(pie_id=pie_id, symbol=symbol, target_pct=pct))
                else:
                    current.target_pct = pct
            session.commit()
        return self.holdings(pie_id)

    def delete_for_account(self, account_id: int) -> None:
        """Remove every pie of an account, with its holdings."""
        from sqlalchemy import delete, select

        from equicast.db.models import PieHoldingTable, PieTable

        with self._database.session() as session:
            pie_ids = select(PieTable.id).where(PieTable.account_id == account_id)
            session.execute(delete(PieHoldingTable).where(PieHoldingTable.pie_id.in_(pie_ids)))
            session.execute(delete(PieTable).where(PieTable.account_id == account_id))
            session.commit()
