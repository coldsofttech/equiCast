"""Reads and writes of the ``accounts`` table."""

from __future__ import annotations

from typing import TYPE_CHECKING, NamedTuple

if TYPE_CHECKING:
    from equicast._db._database import Database
    from equicast._db.models import AccountTable


class AccountRow(NamedTuple):
    """An ``accounts`` row."""

    id: int
    user_id: int
    name: str
    account_type: str
    description: str
    vendor: str
    icon: str | None


def _row(account: AccountTable) -> AccountRow:
    return AccountRow(
        account.id,
        account.user_id,
        account.name,
        account.account_type,
        account.description,
        account.vendor,
        account.icon,
    )


class AccountRepository:
    """Store and look up investment account rows."""

    def __init__(self, database: Database) -> None:
        self._database = database

    def add(
        self,
        user_id: int,
        name: str,
        account_type: str,
        description: str,
        vendor: str,
        icon: str | None,
    ) -> AccountRow:
        """Insert an account and return the stored row.

        Raises:
            AccountExistsError: If the user already has an account with this name.
        """
        from sqlalchemy.exc import IntegrityError

        from equicast._db.models import AccountTable
        from equicast.errors import AccountExistsError

        account = AccountTable(
            user_id=user_id,
            name=name,
            account_type=account_type,
            description=description,
            vendor=vendor,
            icon=icon,
        )
        with self._database.session() as session:
            session.add(account)
            try:
                session.commit()
            except IntegrityError:
                raise AccountExistsError("you already have an account with this name") from None
            return _row(account)

    def for_user(self, user_id: int) -> list[AccountRow]:
        """Return the user's accounts, oldest first."""
        from sqlalchemy import select

        from equicast._db.models import AccountTable

        with self._database.session() as session:
            accounts = session.scalars(
                select(AccountTable)
                .where(AccountTable.user_id == user_id)
                .order_by(AccountTable.id)
            )
            return [_row(account) for account in accounts]

    def find(self, user_id: int, account_id: int) -> AccountRow | None:
        """Return the user's account with this id, or ``None``."""
        from sqlalchemy import select

        from equicast._db.models import AccountTable

        with self._database.session() as session:
            account = session.scalar(
                select(AccountTable).where(
                    AccountTable.id == account_id, AccountTable.user_id == user_id
                )
            )
            return _row(account) if account else None

    def update(
        self,
        user_id: int,
        account_id: int,
        name: str,
        account_type: str,
        description: str,
        vendor: str,
        icon: str | None,
    ) -> AccountRow | None:
        """Overwrite an account's details and return the stored row, or ``None`` if missing.

        Raises:
            AccountExistsError: If the user already has another account with this name.
        """
        from sqlalchemy import select
        from sqlalchemy.exc import IntegrityError

        from equicast._db.models import AccountTable
        from equicast.errors import AccountExistsError

        with self._database.session() as session:
            account = session.scalar(
                select(AccountTable).where(
                    AccountTable.id == account_id, AccountTable.user_id == user_id
                )
            )
            if account is None:
                return None
            account.name = name
            account.account_type = account_type
            account.description = description
            account.vendor = vendor
            account.icon = icon
            try:
                session.commit()
            except IntegrityError:
                raise AccountExistsError("you already have an account with this name") from None
            return _row(account)

    def delete(self, user_id: int, account_id: int) -> bool:
        """Remove an account. Return whether one was removed."""
        from sqlalchemy import delete

        from equicast._db.models import AccountTable

        with self._database.session() as session:
            result = session.execute(
                delete(AccountTable).where(
                    AccountTable.id == account_id, AccountTable.user_id == user_id
                )
            )
            session.commit()
            return int(getattr(result, "rowcount", 0)) > 0
