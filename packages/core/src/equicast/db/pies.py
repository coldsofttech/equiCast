"""Reads and writes of the ``pies`` table."""

from __future__ import annotations

from typing import TYPE_CHECKING, NamedTuple

if TYPE_CHECKING:
    from equicast.db.database import Database
    from equicast.db.models import PieTable


class PieRow(NamedTuple):
    """A ``pies`` row."""

    id: int
    account_id: int
    name: str
    description: str
    icon: str | None


def _row(pie: PieTable) -> PieRow:
    return PieRow(pie.id, pie.account_id, pie.name, pie.description, pie.icon)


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

    def delete_for_account(self, account_id: int) -> None:
        """Remove every pie of an account."""
        from sqlalchemy import delete

        from equicast.db.models import PieTable

        with self._database.session() as session:
            session.execute(delete(PieTable).where(PieTable.account_id == account_id))
            session.commit()
