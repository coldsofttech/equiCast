"""Row types of the ``accounts`` table."""

from __future__ import annotations

from typing import TYPE_CHECKING, NamedTuple

if TYPE_CHECKING:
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
