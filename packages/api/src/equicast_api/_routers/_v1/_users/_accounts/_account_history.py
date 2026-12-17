"""An account's value over time, served under ``/api/v1/users/me/accounts/{account_id}``.

The direct holdings and every pie count together."""

from datetime import date, timedelta
from typing import TYPE_CHECKING, Annotated, Any, Literal

from equicast import AccountHistory
from fastapi import APIRouter, Depends, Query, status

from equicast_api._routers._v1._ids import AccountId
from equicast_api._routers._v1._users._accounts._series import series_fields
from equicast_api._routers._v1._users._accounts._stored_pricing import _stored_priced
from equicast_api._routers._v1._users._accounts._valuation import StoredValued
from equicast_api._routers._v1._users._errors import account_errors
from equicast_api._routers._v1._users._stores import cached_store, store_dependency
from equicast_api._schemas._v1 import (
    AccountHistoryResponse,
    AccountIntradayResponse,
)
from equicast_api._sessions import CurrentSession

if TYPE_CHECKING:
    from equicast import Valuer
    from equicast.pies import Point

router = APIRouter(prefix="/users/me/accounts/{account_id}", tags=["accounts"])

ERRORS: dict[int | str, dict[str, Any]] = {
    status.HTTP_404_NOT_FOUND: {"description": "No such account."},
    status.HTTP_502_BAD_GATEWAY: {"description": "The market data vendor could not be reached."},
}


_history_at = cached_store(AccountHistory)
_get_account_history = store_dependency(_history_at)


Histories = Annotated[AccountHistory, Depends(_get_account_history)]


def _points(
    histories: AccountHistory,
    valued: Valuer,
    ids: tuple[int, int],
    interval: str | None,
) -> tuple[list[Point], int]:
    """Return the value series from the stored prices, and how many symbols had none yet."""
    from equicast.imports import OPENING_DATE
    from equicast.pies import build_value_series, first_trade_date

    with account_errors():
        steps = histories.steps(*ids)
    fallback = (date.today() - timedelta(days=365)).isoformat()
    start = first_trade_date(steps, OPENING_DATE) or fallback
    priced, unpriced = _stored_priced(valued, steps, interval)
    return build_value_series(steps, priced, start), unpriced


@router.get(
    "/value-history",
    summary="Get an account's value over time",
    description=(
        "Return the account's daily worth and cost. It answers at once from the prices stored "
        "so far: a symbol with no stored prices is left out of the worth and counted in "
        "`unpriced_count`, and its prices are fetched in the background, so ask again while "
        "that count is above zero."
    ),
    responses=ERRORS,
)
def get_account_value_history(
    account_id: AccountId,
    session: CurrentSession,
    histories: Histories,
    valued: StoredValued,
) -> AccountHistoryResponse:
    """Return the account's worth and cost on each trading day from its first trade, oldest first.

    Each day values the shares the account held then at that day's close and exchange rate, in
    the user's currency. A symbol with no known price or rate is left out of the worth, not of
    the cost.
    """
    points, unpriced = _points(histories, valued, (session.user.id, account_id), None)
    return AccountHistoryResponse(
        dates=[p.key for p in points],
        **series_fields(points),
        unpriced_count=unpriced,
    )


@router.get(
    "/value-history/intraday",
    summary="Get an account's value over time, intraday",
    description=(
        "Return the account's worth at each stored intraday bar. Like the daily history it "
        "answers from the prices stored so far and counts the symbols still missing in "
        "`unpriced_count`."
    ),
    responses=ERRORS,
)
def get_account_intraday_value(
    account_id: AccountId,
    session: CurrentSession,
    histories: Histories,
    valued: StoredValued,
    interval: Annotated[
        Literal["1h", "5m"],
        Query(description="Bar size: hourly for six months, or five-minute for 60 days."),
    ] = "1h",
) -> AccountIntradayResponse:
    """Return the account's worth at each intraday bar the vendor has, oldest first."""
    points, unpriced = _points(histories, valued, (session.user.id, account_id), interval)
    return AccountIntradayResponse(
        times=[p.key for p in points],
        **series_fields(points),
        unpriced_count=unpriced,
    )
