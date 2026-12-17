"""An account's headline figures, served under ``/api/v1/users/me/accounts/{account_id}``.

Both answer from the prices stored so far and never wait on the market data vendor: a position
without a price is valued at cost and counted in ``unpriced_count``.
"""

from typing import Any

from fastapi import APIRouter, HTTPException, status

from equicast_api._routers._v1._ids import AccountId
from equicast_api._routers._v1._users._accounts._account_history import Histories
from equicast_api._routers._v1._users._accounts._account_metrics_view import _details, _metrics
from equicast_api._routers._v1._users._accounts._valuation import StoredValued
from equicast_api._schemas._v1 import AccountMetricDetailsResponse, AccountMetricsResponse
from equicast_api._sessions import CurrentSession

router = APIRouter(prefix="/users/me/accounts/{account_id}/metrics", tags=["accounts"])

_ERRORS: dict[int | str, dict[str, Any]] = {
    status.HTTP_404_NOT_FOUND: {"description": "No such account."},
}


@router.get(
    "",
    summary="Get an account's metrics",
    description=(
        "Return the account's value, what was invested, profit or loss, holdings count and "
        "income. It answers at once from the prices stored so far: a position still without a "
        "price is valued at cost and counted in `unpriced_count`, and the price is fetched in the "
        "background, so ask again while that count is above zero."
    ),
    responses=_ERRORS,
)
def get_account_metrics(
    account_id: AccountId, session: CurrentSession, valuer: StoredValued
) -> AccountMetricsResponse:
    """Return the account's headline figures, from stored prices."""
    from equicast import NotFoundError, UnknownAccountError

    try:
        session.accounts.get(account_id)
        held = session.holdings.list(account_id)
        pies = session.pies.list(account_id)
        pie_items = [i for pie in pies for i in session.pies.holdings(account_id, pie.id)]
    except (UnknownAccountError, NotFoundError) as exc:
        raise HTTPException(status.HTTP_404_NOT_FOUND, detail=str(exc)) from exc
    return _metrics(held, pie_items, valuer)


@router.get(
    "/details",
    summary="Get an account's metric details",
    description=(
        "Return how many pies and direct holdings the account has, its best and worst holding "
        "and pie, its largest weight, and its realised and unrealised profit. Like the metrics, "
        "it answers from stored prices; a position without one is left out of best, worst and "
        "weight and counted in `unpriced_count`."
    ),
    responses=_ERRORS,
)
def get_account_metric_details(
    account_id: AccountId, session: CurrentSession, valuer: StoredValued, histories: Histories
) -> AccountMetricDetailsResponse:
    """Return the account's breakdown and standouts, from stored prices."""
    from equicast import NotFoundError, UnknownAccountError

    try:
        session.accounts.get(account_id)
        held = session.holdings.list(account_id)
        pies = session.pies.list(account_id)
        pie_items = {pie.id: session.pies.holdings(account_id, pie.id) for pie in pies}
        realised = histories.realised(session.user.id, account_id)
    except (UnknownAccountError, NotFoundError) as exc:
        raise HTTPException(status.HTTP_404_NOT_FOUND, detail=str(exc)) from exc
    return _details(held, pies, pie_items, valuer, realised)
