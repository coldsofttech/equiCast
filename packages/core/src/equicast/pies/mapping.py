from __future__ import annotations

from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from equicast.db import PieRow
    from equicast.models import Pie


def pie_from_row(row: PieRow) -> Pie:
    from equicast.models import Pie

    return Pie(
        id=row.id,
        account_id=row.account_id,
        name=row.name,
        description=row.description,
        icon=row.icon,
    )
