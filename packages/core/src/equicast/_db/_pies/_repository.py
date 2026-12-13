"""Reads and writes of the ``pies`` table."""

from __future__ import annotations

from typing import TYPE_CHECKING

from equicast._db._pies._pies import _PiesPart

if TYPE_CHECKING:
    from equicast._db._pies._rows import PieHoldingRow, PieRow

    pass


class PieRepository(_PiesPart):
    """Store and look up the pies of an account."""

    def update(
        self, account_id: int, pie_id: int, name: str, description: str, icon: str | None
    ) -> PieRow | None:
        """Store new details for the account's pie and return the row, or ``None`` if unknown.

        Raises:
            PieExistsError: If the account already has another pie with this name.
        """
        from sqlalchemy import select
        from sqlalchemy.exc import IntegrityError

        from equicast._db._pies._rows import _row
        from equicast._db.models import PieTable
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

        from equicast._db.models import PieHoldingTable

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

        from equicast._db._goals._cleanup import _delete_for_pie
        from equicast._db.models import PieHoldingTable, PieTable

        with self._database.session() as session:
            _delete_for_pie(session, pie_id)
            session.execute(delete(PieHoldingTable).where(PieHoldingTable.pie_id == pie_id))
            session.execute(delete(PieTable).where(PieTable.id == pie_id))
            session.commit()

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

        from equicast._db.models import PieHoldingTable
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

        from equicast._db._goals._cleanup import _delete_for_account
        from equicast._db.models import PieHoldingTable, PieTable

        with self._database.session() as session:
            _delete_for_account(session, account_id)
            pie_ids = select(PieTable.id).where(PieTable.account_id == account_id)
            session.execute(delete(PieHoldingTable).where(PieHoldingTable.pie_id.in_(pie_ids)))
            session.execute(delete(PieTable).where(PieTable.account_id == account_id))
            session.commit()
