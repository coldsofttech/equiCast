"""Investment accounts (ISA, GIA and so on) kept in the local SQLite database."""

from pathlib import Path

from equicast.config import catalog
from equicast.db import (
    AccountRepository,
    AccountRow,
    Database,
    HoldingRepository,
    PieRepository,
    UserRepository,
)
from equicast.errors import UnknownAccountError, UnknownUserError, ValidationError
from equicast.models import Account
from equicast.settings.general import ACCOUNT_TYPE_CODES

_LIMITS = catalog.section("account_limits")
MAX_NAME_LENGTH: int = _LIMITS["name"]
MAX_DESCRIPTION_LENGTH: int = _LIMITS["description"]
MAX_VENDOR_LENGTH: int = _LIMITS["vendor"]
MAX_ICON_LENGTH: int = _LIMITS["icon"]


def _account(row: AccountRow) -> Account:
    return Account(
        id=row.id,
        user_id=row.user_id,
        name=row.name,
        account_type=row.account_type,
        description=row.description,
        vendor=row.vendor,
        icon=row.icon,
    )


def _validate(
    name: str, account_type: str, description: str, vendor: str, icon: str | None
) -> tuple[str, str, str, str | None]:
    """Return the cleaned details, or raise ``ValidationError`` if any are invalid."""
    name = name.strip()
    description = description.strip()
    vendor = vendor.strip()
    icon = (icon or "").strip() or None
    if not name:
        raise ValidationError("name must not be empty")
    if account_type not in ACCOUNT_TYPE_CODES:
        raise ValidationError(f"account type must be one of: {', '.join(ACCOUNT_TYPE_CODES)}")
    limits = (
        ("name", name, MAX_NAME_LENGTH),
        ("description", description, MAX_DESCRIPTION_LENGTH),
        ("vendor", vendor, MAX_VENDOR_LENGTH),
        ("icon", icon or "", MAX_ICON_LENGTH),
    )
    for label, value, limit in limits:
        if len(value) > limit:
            raise ValidationError(f"{label} must be at most {limit} characters")
    return name, description, vendor, icon


class AccountStore:
    """Create, change and list a user's investment accounts."""

    def __init__(self, path: Path | None = None) -> None:
        database = Database(path)
        self._users = UserRepository(database)
        self._accounts = AccountRepository(database)
        self._holdings = HoldingRepository(database)
        self._pies = PieRepository(database)

    def create(
        self,
        user_id: int,
        name: str,
        account_type: str,
        description: str = "",
        vendor: str = "",
        icon: str | None = None,
    ) -> Account:
        """Add an account for a user.

        Raises:
            ValidationError: If the name is empty, a value is too long or the type is unsupported.
            AccountExistsError: If the user already has an account with this name.
            UnknownUserError: If no user has this id.
        """
        name, description, vendor, icon = _validate(name, account_type, description, vendor, icon)
        if self._users.find_by_id(user_id) is None:
            raise UnknownUserError("user not found")
        return _account(self._accounts.add(user_id, name, account_type, description, vendor, icon))

    def for_user(self, user_id: int) -> list[Account]:
        """Return the user's accounts, oldest first."""
        return [_account(row) for row in self._accounts.for_user(user_id)]

    def get(self, user_id: int, account_id: int) -> Account:
        """Return one of the user's accounts.

        Raises:
            UnknownAccountError: If the user has no account with this id.
        """
        row = self._accounts.find(user_id, account_id)
        if row is None:
            raise UnknownAccountError("account not found")
        return _account(row)

    def update(
        self,
        user_id: int,
        account_id: int,
        name: str,
        account_type: str,
        description: str = "",
        vendor: str = "",
        icon: str | None = None,
    ) -> Account:
        """Change an account's details.

        Raises:
            ValidationError: If the name is empty, a value is too long or the type is unsupported.
            AccountExistsError: If the user already has another account with this name.
            UnknownAccountError: If the user has no account with this id.
        """
        name, description, vendor, icon = _validate(name, account_type, description, vendor, icon)
        row = self._accounts.update(
            user_id, account_id, name, account_type, description, vendor, icon
        )
        if row is None:
            raise UnknownAccountError("account not found")
        return _account(row)

    def delete(self, user_id: int, account_id: int) -> None:
        """Remove an account.

        Raises:
            UnknownAccountError: If the user has no account with this id.
        """
        if not self._accounts.delete(user_id, account_id):
            raise UnknownAccountError("account not found")
        self._holdings.delete_for_account(account_id)
        self._pies.delete_for_account(account_id)
