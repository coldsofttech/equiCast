from __future__ import annotations

from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from equicast._db import AccountRow
    from equicast.models import Account


def _account_from_row(row: AccountRow) -> Account:
    from equicast.models import Account

    return Account(
        id=row.id,
        user_id=row.user_id,
        name=row.name,
        account_type=row.account_type,
        description=row.description,
        vendor=row.vendor,
        icon=row.icon,
    )
