"""A pie's value over time, served under
``/api/v1/users/me/accounts/{account_id}/pies/{pie_id}``."""

from typing import Annotated, Any, Literal

from fastapi import APIRouter, Query, status

from equicast_api._routers._v1._ids import AccountId, PieId
from equicast_api._routers._v1._users._accounts._day_pricing import _day_priced
from equicast_api._routers._v1._users._accounts._pie_pricing import Histories, _points
from equicast_api._routers._v1._users._accounts._series import series_fields
from equicast_api._routers._v1._users._accounts._valuation import (
    PreviousClose,
    StoredValued,
    Valued,
)
from equicast_api._routers._v1._users._errors import account_errors
from equicast_api._schemas._v1 import (
    PieHistoryResponse,
    PieIntradayResponse,
    PieSummaryResponse,
    PieTodayResponse,
)
from equicast_api._sessions import CurrentSession

router = APIRouter(prefix="/users/me/accounts/{account_id}/pies/{pie_id}", tags=["pies"])

_ERRORS: dict[int | str, dict[str, Any]] = {
    status.HTTP_404_NOT_FOUND: {"description": "No such account or pie."},
    status.HTTP_502_BAD_GATEWAY: {"description": "The market data vendor could not be reached."},
}


@router.get(
    "/value-history",
    summary="Get a pie's value over time",
    description="Returns the pie's daily worth and cost. It answers at once from the prices "
    "stored so far: a symbol with no stored prices is left out of the worth and counted in "
    "`unpriced_count`, and its prices are fetched in the background, so ask again while it is "
    "above zero.",
    responses=_ERRORS,
)
def get_pie_value_history(
    account_id: AccountId,
    pie_id: PieId,
    session: CurrentSession,
    histories: Histories,
    valued: StoredValued,
) -> PieHistoryResponse:
    """Return the pie's worth and cost on each trading day from its first trade, oldest first.

    Each day values the shares the pie held then at that day's close and exchange rate, in the
    user's currency. A quantity the pie holds that no trade explains counts from the first trade.
    A symbol with no stored price or rate is left out of the worth, not of the cost.
    """
    points, unpriced = _points(histories, valued, (session.user.id, account_id, pie_id), None)
    return PieHistoryResponse(
        dates=[p.key for p in points],
        unpriced_count=unpriced,
        **series_fields(points),
    )


@router.get(
    "/value-history/intraday",
    summary="Get a pie's value over time, intraday",
    description="Returns the pie's worth at each stored intraday bar. Like the daily history it "
    "answers from the prices stored so far and counts the symbols still missing in "
    "`unpriced_count`.",
    responses=_ERRORS,
)
def get_pie_intraday_value(
    account_id: AccountId,
    pie_id: PieId,
    session: CurrentSession,
    histories: Histories,
    valued: StoredValued,
    interval: Annotated[
        Literal["1h", "5m"],
        Query(description="Bar size: hourly for six months, or five-minute for 60 days."),
    ] = "1h",
) -> PieIntradayResponse:
    """Return the pie's worth at each stored intraday bar, oldest first.

    Shares and cost are those held on the bar's day; exchange rates are that day's close.
    """
    points, unpriced = _points(histories, valued, (session.user.id, account_id, pie_id), interval)
    return PieIntradayResponse(
        times=[p.key for p in points],
        unpriced_count=unpriced,
        **series_fields(points),
    )


@router.get("/summary", summary="Get a pie's realised profit and today's change", responses=_ERRORS)
def get_pie_summary(
    account_id: AccountId,
    pie_id: PieId,
    session: CurrentSession,
    histories: Histories,
    valued: Valued,
    previous_of: PreviousClose,
) -> PieSummaryResponse:
    """Return the profit the pie's sells locked in and its change since the previous close.

    Today's change values the shares held now at each holding's previous close and latest price,
    in the user's currency, from the live quotes. It is null when no holding has a previous close.
    """
    from equicast.pies import day_change

    with account_errors(market=True):
        steps = histories.steps(session.user.id, account_id, pie_id)
        realised = histories.realised(session.user.id, account_id, pie_id)
        change, before = day_change(steps, _day_priced(valued, previous_of, steps))
    return PieSummaryResponse(
        realised=realised,
        today_change=change if before else None,
        today_pct=change / before * 100 if before else None,
    )


@router.get(
    "/today",
    summary="Get a pie's change since the previous close",
    description="Returns the change in the pie's value, and its percentage, since the "
    "previous close, from the live quotes. Both are null when no holding has a previous close.",
    responses=_ERRORS,
)
def get_pie_today(
    account_id: AccountId,
    pie_id: PieId,
    session: CurrentSession,
    histories: Histories,
    valued: Valued,
    previous_of: PreviousClose,
) -> PieTodayResponse:
    """Return today's change for the shares the pie holds now, in the user's currency."""
    from equicast.pies import day_change

    with account_errors(market=True):
        steps = histories.steps(session.user.id, account_id, pie_id)
        change, before = day_change(steps, _day_priced(valued, previous_of, steps))
    return PieTodayResponse(
        change=change if before else None,
        pct=change / before * 100 if before else None,
    )
