"""A pie's quick figures, under ``/api/v1/users/me/accounts/{account_id}/pies/{pie_id}``.

Like the account's, they answer from stored data and the prices stored so far, and never wait on
the market data vendor: a position without a price is valued at cost and counted in
``unpriced_count``.
"""

from typing import Any

from fastapi import APIRouter, status

from equicast_api._routers._v1._ids import AccountId, PieId
from equicast_api._routers._v1._market._common import icon_url
from equicast_api._routers._v1._users._accounts._account_metrics_view import _details, _metrics
from equicast_api._routers._v1._users._accounts._pie_pricing import Histories
from equicast_api._routers._v1._users._accounts._valuation import StoredValued
from equicast_api._routers._v1._users._errors import account_errors
from equicast_api._schemas._v1 import (
    AccountMetricDetailsResponse,
    AccountMetricsResponse,
    HoldingQuantityResponse,
)
from equicast_api._schemas._v1._users._accounts._holding_icons import HoldingIconsResponse
from equicast_api._schemas._v1._users._accounts._pie_info import PieInfoResponse
from equicast_api._sessions import CurrentSession

router = APIRouter(prefix="/users/me/accounts/{account_id}/pies/{pie_id}", tags=["pies"])

_ERRORS: dict[int | str, dict[str, Any]] = {
    status.HTTP_404_NOT_FOUND: {"description": "No such account or pie."},
}


def _items(session: CurrentSession, account_id: int, pie_id: int) -> list[Any]:
    """Return the pie's holdings as stored, after checking that the pie exists."""
    with account_errors():
        session.pies.get(account_id, pie_id)
        return list(session.pies.holdings_by_pie(account_id).get(pie_id, []))


@router.get(
    "/info",
    summary="Get a pie's details",
    description="Return only the pie's own details: name, description, icon, its account's name "
    "and whether it has any transactions. Nothing is valued and no market data is looked up, so "
    "it answers straight from the database.",
    responses=_ERRORS,
)
def get_pie_info(
    account_id: AccountId, pie_id: PieId, session: CurrentSession, histories: Histories
) -> PieInfoResponse:
    """Return one pie's name, description and icon."""

    with account_errors():
        account = session.accounts.get(account_id)
        pie = session.pies.get(account_id, pie_id)
    return PieInfoResponse(
        id=pie.id,
        name=pie.name,
        description=pie.description,
        icon=pie.icon,
        account_name=account.name,
        has_transactions=bool(histories.steps(session.user.id, account_id, pie_id)),
    )


@router.get(
    "/metrics",
    summary="Get a pie's metrics",
    description="Return the pie's value, what was invested, profit or loss, holdings count and "
    "income. It answers at once from the prices stored so far: a position still without a price "
    "is valued at cost and counted in `unpriced_count`, so ask again while that is above zero.",
    responses=_ERRORS,
)
def get_pie_metrics(
    account_id: AccountId, pie_id: PieId, session: CurrentSession, valuer: StoredValued
) -> AccountMetricsResponse:
    """Return the pie's headline figures, from stored prices."""
    return _metrics([], _items(session, account_id, pie_id), valuer)


@router.get(
    "/metrics/details",
    summary="Get a pie's metric details",
    description="Return the pie's best and worst holding, its largest weight, and its realised "
    "and unrealised profit, from stored prices. The pie and direct counts and the best and worst "
    "pie are zero or null, as a pie holds neither.",
    responses=_ERRORS,
)
def get_pie_metric_details(
    account_id: AccountId,
    pie_id: PieId,
    session: CurrentSession,
    valuer: StoredValued,
    histories: Histories,
) -> AccountMetricDetailsResponse:
    """Return the pie's standouts, from stored prices."""
    items = _items(session, account_id, pie_id)
    realised = histories.realised(session.user.id, account_id, pie_id)
    return _details([], [], {pie_id: items}, valuer, realised)


@router.get(
    "/holdings/quantities",
    summary="List a pie's holding quantities",
    description="Return each symbol the pie holds with its quantity, from stored data only: "
    "nothing is priced, so it answers at once.",
    responses=_ERRORS,
)
def list_pie_holding_quantities(
    account_id: AccountId, pie_id: PieId, session: CurrentSession
) -> list[HoldingQuantityResponse]:
    """Return each symbol the pie holds with its quantity."""
    return [
        HoldingQuantityResponse(ticker=item.symbol, quantity=item.quantity)
        for item in _items(session, account_id, pie_id)
    ]


@router.get(
    "/holding-icons",
    summary="Get the icons of a pie's holdings",
    description="Return the link to each holding's company icon, built from the website kept in "
    "the market database, so it answers at once. A holding whose website is not stored yet is "
    "null; it is queued for the background market update, so a later call finds it.",
    responses=_ERRORS,
)
def get_pie_holding_icons(
    account_id: AccountId, pie_id: PieId, session: CurrentSession
) -> HoldingIconsResponse:
    """Return the icon link of each holding whose website is stored."""

    from equicast_api._stored_icons import stored_icon_websites

    tickers = [item.symbol.upper() for item in _items(session, account_id, pie_id)]
    websites = stored_icon_websites(tickers)
    return HoldingIconsResponse(
        icons={t: icon_url(websites[t]) if t in websites else None for t in tickers}
    )
