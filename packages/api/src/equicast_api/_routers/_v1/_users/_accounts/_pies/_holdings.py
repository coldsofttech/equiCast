"""Moving quantity between an account and its pies, and a pie's holdings and allocations."""

from equicast_api._routers._v1._ids import AccountId, PieId
from equicast_api._routers._v1._market._common import Market
from equicast_api._routers._v1._users._accounts._pies._errors import (
    _MOVE_ERRORS,
    _PIE_ERRORS,
    _REPLACE_ERRORS,
)
from equicast_api._routers._v1._users._accounts._pies._responses import _holding_responses
from equicast_api._routers._v1._users._accounts._pies._router import _new_router
from equicast_api._routers._v1._users._accounts._valuation import Valued
from equicast_api._routers._v1._users._errors import account_errors
from equicast_api._schemas._v1 import PieAllocationsReplace, PieHoldingResponse, PieMove
from equicast_api._sessions import CurrentSession

_router = _new_router()


@_router.post(
    "/{pie_id}/import",
    summary="Move an account holding into a pie",
    responses=_MOVE_ERRORS,
)
def import_into_pie(
    account_id: AccountId,
    pie_id: PieId,
    body: PieMove,
    session: CurrentSession,
    valued: Valued,
    market: Market,
) -> list[PieHoldingResponse]:
    """Move a percentage of an account holding's quantity, and its cost, into the pie.

    The account no longer holds what moved. Targets never change; a symbol new to the pie starts
    at a 0% target.
    """

    with account_errors(invalid=True):
        holdings = session.pies.import_holding(
            account_id, pie_id, body.symbol, body.percent, valued.price
        )
    return _holding_responses(holdings, valued, market, session)


@_router.post(
    "/{pie_id}/export",
    summary="Move a pie holding into the account",
    responses=_MOVE_ERRORS,
)
def export_from_pie(
    account_id: AccountId,
    pie_id: PieId,
    body: PieMove,
    session: CurrentSession,
    valued: Valued,
    market: Market,
) -> list[PieHoldingResponse]:
    """Move a percentage of a pie holding's quantity, and its cost, into the account.

    The pie keeps the row and its target, even when its quantity reaches zero.
    """

    with account_errors(invalid=True):
        holdings = session.pies.export_holding(
            account_id, pie_id, body.symbol, body.percent, valued.price
        )
    return _holding_responses(holdings, valued, market, session)


@_router.get("/{pie_id}/holdings", summary="List a pie's holdings", responses=_PIE_ERRORS)
def list_pie_holdings(
    account_id: AccountId,
    pie_id: PieId,
    session: CurrentSession,
    valued: Valued,
    market: Market,
) -> list[PieHoldingResponse]:
    """Return the pie's holdings with target, actual weight and drift, oldest first.

    Actual weight is each holding's value (quantity x latest price) over the pie's total value.
    A holding with a quantity but no known price has null value, weight and drift.
    """

    with account_errors():
        holdings = session.pies.holdings(account_id, pie_id, valued.price)
    return _holding_responses(holdings, valued, market, session)


@_router.put("/{pie_id}/holdings", summary="Replace a pie's allocations", responses=_REPLACE_ERRORS)
def replace_pie_holdings(
    account_id: AccountId,
    pie_id: PieId,
    body: PieAllocationsReplace,
    session: CurrentSession,
    valued: Valued,
    market: Market,
) -> list[PieHoldingResponse]:
    """Store the pie's whole allocation set at once, or nothing at all.

    A non-empty set must total exactly 100%, with no repeated symbol and each allocation above 0
    and at most 100, to 2 decimals. Symbols already in the pie keep their quantity; new ones
    start at zero. Leaving out a symbol that still has a quantity is refused.
    """
    from equicast import PieHoldingInUseError

    with account_errors(PieHoldingInUseError, invalid=True):
        holdings = session.pies.replace_holdings(
            account_id,
            pie_id,
            [(item.symbol, item.target_pct) for item in body.allocations],
            valued.price,
        )
    return _holding_responses(holdings, valued, market, session)
