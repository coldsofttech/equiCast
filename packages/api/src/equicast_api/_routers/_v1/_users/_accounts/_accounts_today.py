"""Today's change for each listed account, from the prices stored so far."""

from __future__ import annotations

from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from collections.abc import Callable

    from equicast import AccountHistory, Valuer

    from equicast_api._schemas._v1 import AccountResponse


def _with_today(
    accounts: list[AccountResponse],
    user_id: int,
    histories: AccountHistory,
    valuer: Valuer,
    previous_of: Callable[[str], float | None],
) -> list[AccountResponse]:
    """Return the accounts with their change since the previous close filled in.

    The change reads the stored quotes only, so the list never waits on the market vendor. An
    account with no previous close keeps both figures null.
    """
    from equicast.pies import day_change

    from equicast_api._routers._v1._users._accounts._day_pricing import _day_priced

    result = []
    for account in accounts:
        steps = histories.steps(user_id, account.id)
        change, before = day_change(steps, _day_priced(valuer, previous_of, steps))
        result.append(
            account.model_copy(
                update={
                    "today_change": change if before else None,
                    "today_pct": change / before * 100 if before else None,
                }
            )
        )
    return result
