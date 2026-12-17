"""An account's realised profit and today's change, under ``/api/v1/users/me/accounts/{id}``."""

from fastapi import APIRouter

from equicast_api._routers._v1._ids import AccountId
from equicast_api._routers._v1._users._accounts._account_history import ERRORS, Histories
from equicast_api._routers._v1._users._accounts._day_pricing import _day_priced
from equicast_api._routers._v1._users._accounts._valuation import PreviousClose, Valued
from equicast_api._routers._v1._users._errors import account_errors
from equicast_api._schemas._v1 import AccountTodayResponse, PieSummaryResponse
from equicast_api._sessions import CurrentSession

router = APIRouter(prefix="/users/me/accounts/{account_id}", tags=["accounts"])


@router.get(
    "/summary", summary="Get an account's realised profit and today's change", responses=ERRORS
)
def get_account_summary(
    account_id: AccountId,
    session: CurrentSession,
    histories: Histories,
    valued: Valued,
    previous_of: PreviousClose,
) -> PieSummaryResponse:
    """Return the profit the account's sells locked in and its change since the previous close.

    Today's change values the shares held now at each holding's previous close and latest price,
    in the user's currency, from the live quotes. It is null when no holding has a previous close.
    """
    from equicast.pies import day_change

    with account_errors(market=True):
        steps = histories.steps(session.user.id, account_id)
        realised = histories.realised(session.user.id, account_id)
        change, before = day_change(steps, _day_priced(valued, previous_of, steps))
    return PieSummaryResponse(
        realised=realised,
        today_change=change if before else None,
        today_pct=change / before * 100 if before else None,
    )


@router.get(
    "/today",
    summary="Get an account's change since the previous close",
    description="Returns the change in the account's value, and its percentage, since the "
    "previous close, from the live quotes. Both are null when no holding has a previous close.",
    responses=ERRORS,
)
def get_account_today(
    account_id: AccountId,
    session: CurrentSession,
    histories: Histories,
    valued: Valued,
    previous_of: PreviousClose,
) -> AccountTodayResponse:
    """Return today's change for the shares held now, in the user's currency."""
    from equicast.pies import day_change

    with account_errors(market=True):
        steps = histories.steps(session.user.id, account_id)
        change, before = day_change(steps, _day_priced(valued, previous_of, steps))
    return AccountTodayResponse(
        change=change if before else None,
        pct=change / before * 100 if before else None,
    )
