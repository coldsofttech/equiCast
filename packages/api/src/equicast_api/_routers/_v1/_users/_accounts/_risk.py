"""The risk level of a pie and of an account, served under
``/api/v1/users/me/accounts/{account_id}``."""

from fastapi import APIRouter, status

from equicast_api._routers._v1._ids import AccountId, PieId
from equicast_api._routers._v1._market._common import Market
from equicast_api._routers._v1._users._accounts._account_allocation import _account_positions
from equicast_api._routers._v1._users._accounts._pie_allocation import _positions
from equicast_api._routers._v1._users._accounts._risk_answer import _portfolio_risk
from equicast_api._routers._v1._users._accounts._valuation import Valued
from equicast_api._schemas._v1 import PortfolioRiskResponse
from equicast_api._sessions import CurrentSession

router = APIRouter(prefix="/users/me/accounts/{account_id}")


@router.get(
    "/risk",
    summary="Get an account's risk level",
    tags=["accounts"],
    responses={status.HTTP_404_NOT_FOUND: {"description": "No such account."}},
)
def get_account_risk(
    account_id: AccountId,
    session: CurrentSession,
    market: Market,
    valued: Valued,
) -> PortfolioRiskResponse:
    """Return the account's risk level, from 1 to 7, with the figures behind it.

    Today's weights of every holding, direct and in pies, are applied to their past weekly returns
    in the user's currency. Holdings that cannot be measured are in `unrated`, and `coverage` says
    how much of the value was. With too little of it the `level` is null and `reason` says why.
    Guidance only, not advice.

    Pro, with a licensed add-on: `composition` by level and the biggest `contributors`. Without it
    `pro_locked` is true and these are `null`.
    """
    values = _account_positions(session, account_id, valued)
    return _portfolio_risk(values, market, valued.currency)


@router.get(
    "/pies/{pie_id}/risk",
    summary="Get a pie's risk level",
    tags=["pies"],
    responses={status.HTTP_404_NOT_FOUND: {"description": "No such account or pie."}},
)
def get_pie_risk(
    account_id: AccountId,
    pie_id: PieId,
    session: CurrentSession,
    market: Market,
    valued: Valued,
) -> PortfolioRiskResponse:
    """Return the pie's risk level, from 1 to 7, with the figures behind it.

    Today's weights are applied to the holdings' past weekly returns in the user's currency.
    Holdings that cannot be measured are in `unrated`, and `coverage` says how much of the value
    was. With too little of it the `level` is null and `reason` says why. Guidance only, not
    advice.

    Pro, with a licensed add-on: `composition` by level and the biggest `contributors`. Without it
    `pro_locked` is true and these are `null`.
    """
    values = _positions(session, account_id, pie_id, valued)
    return _portfolio_risk(values, market, valued.currency)
