"""Finds and adds users."""

from __future__ import annotations

from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from equicast._db._database import Database
    from equicast._db._users._rows import UserRow


class _LookupsPart:
    """Finds and adds users."""

    def __init__(self, database: Database) -> None:
        self._database = database

    def any(self) -> bool:
        """Return whether any user exists."""
        from sqlalchemy import select

        from equicast._db.models import UserTable

        with self._database.session() as session:
            return session.scalar(select(UserTable.id).limit(1)) is not None

    def usernames(self) -> list[str]:
        """Return every username, oldest account first."""
        from sqlalchemy import select

        from equicast._db.models import UserTable

        with self._database.session() as session:
            return list(session.scalars(select(UserTable.username).order_by(UserTable.id)))

    def profiles(self) -> list[tuple[str, bytes | None, str | None]]:
        """Return each ``(username, picture, picture type)``, oldest account first."""
        from sqlalchemy import select

        from equicast._db.models import UserTable

        with self._database.session() as session:
            rows = session.execute(
                select(UserTable.username, UserTable.picture, UserTable.picture_type).order_by(
                    UserTable.id
                )
            )
            return [(username, picture, picture_type) for username, picture, picture_type in rows]

    def add(self, username: str, salt: bytes, password_hash: bytes) -> int:
        """Insert a user and return its id.

        Raises:
            UserExistsError: If the username is already taken.
        """
        from sqlalchemy.exc import IntegrityError

        from equicast._db.models import UserTable
        from equicast.errors import UserExistsError

        user = UserTable(username=username, salt=salt, password_hash=password_hash)
        with self._database.session() as session:
            session.add(user)
            try:
                session.commit()
            except IntegrityError:
                raise UserExistsError("username is already taken") from None
            return user.id

    def find(self, username: str) -> UserRow | None:
        """Return the user with this username, or ``None``."""
        from sqlalchemy import select

        from equicast._db._users._rows import _user_row
        from equicast._db.models import UserTable

        with self._database.session() as session:
            user = session.scalar(select(UserTable).where(UserTable.username == username))
            return _user_row(user) if user else None

    def guids(self) -> list[str]:
        """Return every user's cache GUID, oldest account first."""
        from sqlalchemy import select

        from equicast._db.models import UserTable

        with self._database.session() as session:
            return list(session.scalars(select(UserTable.guid).order_by(UserTable.id)))

    def live_refresh_minutes(self) -> list[int]:
        """Return the live price refresh interval every user had chosen."""
        from sqlalchemy import select

        from equicast._db.models import UserTable

        with self._database.session() as session:
            return list(session.scalars(select(UserTable.live_refresh_minutes)))

    def currencies(self) -> set[str]:
        """Return the default currency of every user."""
        from sqlalchemy import select

        from equicast._db.models import UserTable

        with self._database.session() as session:
            return set(session.scalars(select(UserTable.currency)))

    def guid_of(self, user_id: int) -> str | None:
        """Return the GUID that names this user's cache folders, or ``None`` if there is no user."""
        from sqlalchemy import select

        from equicast._db.models import UserTable

        with self._database.session() as session:
            return session.scalar(select(UserTable.guid).where(UserTable.id == user_id))

    def id_of_guid(self, guid: str) -> int | None:
        """Return the id of the user whose cache GUID this is, or ``None`` if there is none."""
        from sqlalchemy import select

        from equicast._db.models import UserTable

        with self._database.session() as session:
            return session.scalar(select(UserTable.id).where(UserTable.guid == guid))

    def find_by_id(self, user_id: int) -> UserRow | None:
        """Return the user with this id, or ``None``."""
        from equicast._db._users._rows import _user_row
        from equicast._db.models import UserTable

        with self._database.session() as session:
            user = session.get(UserTable, user_id)
            return _user_row(user) if user else None
