"""Investment accounts (ISA, GIA and so on) kept in the local SQLite database."""

from pathlib import Path

from equicast.db import AccountRepository, AccountRow, Database, UserRepository
from equicast.errors import UnknownUserError
from equicast.models import Account

ACCOUNT_TYPES = ("ISA", "GIA", "SIPP", "LISA", "JISA")
MAX_NAME_LENGTH = 100
MAX_DESCRIPTION_LENGTH = 500
MAX_VENDOR_LENGTH = 100
MAX_ICON_LENGTH = 100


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


class AccountStore:
    """Create and list a user's investment accounts."""

    def __init__(self, path: Path | None = None) -> None:
        database = Database(path)
        self._users = UserRepository(database)
        self._accounts = AccountRepository(database)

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
            ValueError: If the name is empty, a value is too long or the type is unsupported.
            AccountExistsError: If the user already has an account with this name.
            UnknownUserError: If no user has this id.
        """
        name = name.strip()
        description = description.strip()
        vendor = vendor.strip()
        icon = (icon or "").strip() or None
        if not name:
            raise ValueError("name must not be empty")
        if account_type not in ACCOUNT_TYPES:
            raise ValueError(f"account type must be one of: {', '.join(ACCOUNT_TYPES)}")
        limits = (
            ("name", name, MAX_NAME_LENGTH),
            ("description", description, MAX_DESCRIPTION_LENGTH),
            ("vendor", vendor, MAX_VENDOR_LENGTH),
            ("icon", icon or "", MAX_ICON_LENGTH),
        )
        for label, value, limit in limits:
            if len(value) > limit:
                raise ValueError(f"{label} must be at most {limit} characters")
        if self._users.find_by_id(user_id) is None:
            raise UnknownUserError("user not found")
        return _account(self._accounts.add(user_id, name, account_type, description, vendor, icon))

    def for_user(self, user_id: int) -> list[Account]:
        """Return the user's accounts, oldest first."""
        return [_account(row) for row in self._accounts.for_user(user_id)]
