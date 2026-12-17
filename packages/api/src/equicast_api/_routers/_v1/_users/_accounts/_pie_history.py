"""A pie's value over time, served under
``/api/v1/users/me/accounts/{account_id}/pies/{pie_id}``."""

from typing import Annotated, Any, Literal

from fastapi import APIRouter, Query, status

from equicast_api._routers._v1._ids import AccountId, PieId
from equicast_api._routers._v1._market._common import Market
from equicast_api._routers._v1._users._accounts._pie_pricing import Histories, _points, _priced
from equicast_api._routers._v1._users._accounts._series import series_fields
from equicast_api._routers._v1._users._accounts._valuation import Valued
from equicast_api._routers._v1._users._errors import account_errors
from equicast_api._schemas._v1 import (
    PieHistoryResponse,
    PieIntradayResponse,
    PieSummaryResponse,
)
from equicast_api._sessions import CurrentSession

router = APIRouter(prefix="/users/me/accounts/{account_id}/pies/{pie_id}", tags=["pies"])

_ERRORS: dict[int | str, dict[str, Any]] = {
    status.HTTP_404_NOT_FOUND: {"description": "No such account or pie."},
    status.HTTP_502_BAD_GATEWAY: {"description": "The market data vendor could not be reached."},
}


@router.get("/value-history", summary="Get a pie's value over time", responses=_ERRORS)
def get_pie_value_history(
    account_id: AccountId,
    pie_id: PieId,
    session: CurrentSession,
    histories: Histories,
    market: Market,
    valued: Valued,
) -> PieHistoryResponse:
    """Return the pie's worth and cost on each trading day from its first trade, oldest first.

    Each day values the shares the pie held then at that day's close and exchange rate, in the
    user's currency. A quantity the pie holds that no trade explains counts from the first trade.
    A symbol with no known price or rate is left out of the worth, not of the cost.
    """
    points = _points(histories, market, valued, (session.user.id, account_id, pie_id), None)
    return PieHistoryResponse(
        dates=[p.key for p in points],
        **series_fields(points),
    )


@router.get(
    "/value-history/intraday", summary="Get a pie's value over time, intraday", responses=_ERRORS
)
def get_pie_intraday_value(
    account_id: AccountId,
    pie_id: PieId,
    session: CurrentSession,
    histories: Histories,
    market: Market,
    valued: Valued,
    interval: Annotated[
        Literal["1h", "5m"],
        Query(description="Bar size: hourly for six months, or five-minute for 60 days."),
    ] = "1h",
) -> PieIntradayResponse:
    """Return the pie's worth at each intraday bar the vendor has, oldest first.

    Shares and cost are those held on the bar's day; exchange rates are that day's close.
    """
    points = _points(histories, market, valued, (session.user.id, account_id, pie_id), interval)
    return PieIntradayResponse(
        times=[p.key for p in points],
        **series_fields(points),
    )


@router.get("/summary", summary="Get a pie's realised profit and today's change", responses=_ERRORS)
def get_pie_summary(
    account_id: AccountId,
    pie_id: PieId,
    session: CurrentSession,
    histories: Histories,
    market: Market,
    valued: Valued,
) -> PieSummaryResponse:
    """Return the profit the pie's sells locked in and its change since the previous close.

    Today's change values the shares held now at each holding's last two closes, in the user's
    currency. It is null when no holding has two closes.
    """
    from equicast.pies import day_change

    with account_errors(market=True):
        steps = histories.steps(session.user.id, account_id, pie_id)
        realised = histories.realised(session.user.id, account_id, pie_id)
        change, before = day_change(steps, _priced(market, valued, steps, None))
    return PieSummaryResponse(
        realised=realised,
        today_change=change if before else None,
        today_pct=change / before * 100 if before else None,
    )
