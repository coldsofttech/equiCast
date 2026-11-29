"""Pies kept in an investment account."""

from pathlib import Path

from equicast.config import catalog
from equicast.db import AccountRepository, Database, PieRepository, PieRow
from equicast.errors import UnknownAccountError, ValidationError
from equicast.models import Pie

_LIMITS = catalog.section("pie_limits")
MAX_NAME_LENGTH: int = _LIMITS["name"]
MAX_DESCRIPTION_LENGTH: int = _LIMITS["description"]
MAX_ICON_LENGTH: int = _LIMITS["icon"]


def _pie(row: PieRow) -> Pie:
    return Pie(
        id=row.id,
        account_id=row.account_id,
        name=row.name,
        description=row.description,
        icon=row.icon,
    )


def _validate(name: str, description: str, icon: str | None) -> tuple[str, str, str | None]:
    """Return the cleaned details, or raise ``ValidationError`` if any are invalid."""
    name = name.strip()
    description = description.strip()
    icon = (icon or "").strip() or None
    if not name:
        raise ValidationError("name must not be empty")
    limits = (
        ("name", name, MAX_NAME_LENGTH),
        ("description", description, MAX_DESCRIPTION_LENGTH),
        ("icon", icon or "", MAX_ICON_LENGTH),
    )
    for label, value, limit in limits:
        if len(value) > limit:
            raise ValidationError(f"{label} must be at most {limit} characters")
    return name, description, icon


class PieStore:
    """Add and list the pies of a user's accounts."""

    def __init__(self, path: Path | None = None) -> None:
        database = Database(path)
        self._accounts = AccountRepository(database)
        self._pies = PieRepository(database)

    def add(
        self,
        user_id: int,
        account_id: int,
        name: str,
        description: str = "",
        icon: str | None = None,
    ) -> Pie:
        """Add a pie to one of the user's accounts.

        Raises:
            ValidationError: If the name is empty or a value is too long.
            UnknownAccountError: If the user has no account with this id.
            PieExistsError: If the account already has a pie with this name.
        """
        name, description, icon = _validate(name, description, icon)
        self._require_account(user_id, account_id)
        return _pie(self._pies.add(account_id, name, description, icon))

    def for_account(self, user_id: int, account_id: int) -> list[Pie]:
        """Return the account's pies, oldest first.

        Raises:
            UnknownAccountError: If the user has no account with this id.
        """
        self._require_account(user_id, account_id)
        return [_pie(row) for row in self._pies.for_account(account_id)]

    def _require_account(self, user_id: int, account_id: int) -> None:
        if self._accounts.find(user_id, account_id) is None:
            raise UnknownAccountError("account not found")
