"""What every account is worth together, served under ``/api/v1/users/me/accounts/totals``."""

from fastapi import APIRouter

from equicast_api._routers._v1._users._accounts._valuation import StoredValued
from equicast_api._schemas._v1 import AccountTotalsResponse
from equicast_api._sessions import CurrentSession

router = APIRouter(prefix="/users/me/accounts", tags=["accounts"])


@router.get(
    "/totals",
    summary="Get the totals across all accounts",
    description=(
        "Return the value, cost and profit or loss of every account added together, however "
        "many pages the list has. It answers at once from the prices stored so far: a position "
        "still without a price is valued at cost and counted in `unpriced_count`, so ask again "
        "while that count is above zero."
    ),
)
def get_accounts_totals(session: CurrentSession, valuer: StoredValued) -> AccountTotalsResponse:
    """Return the totals across all of the user's accounts, from stored prices."""
    from equicast import total_of

    from equicast_api._routers._v1._users._accounts._account_view import _load, _values_of
    from equicast_api._routers._v1._users._accounts._unpriced import unpriced_count

    loaded = [_load(account, session) for account in session.accounts.list()]
    valuer.warm([ticker for found in loaded for ticker in found.tickers])
    values = [_values_of(found, valuer) for found in loaded]
    total = total_of(value for each in values for value in each)
    unpriced = sum(
        unpriced_count(found.held, each) for found, each in zip(loaded, values, strict=True)
    )
    return AccountTotalsResponse(
        value=total.value,
        cost=total.cost,
        profit=total.profit,
        profit_pct=total.profit_pct,
        unpriced_count=unpriced,
    )
