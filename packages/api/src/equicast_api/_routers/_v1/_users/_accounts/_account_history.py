"""An account's value over time, served under ``/api/v1/users/me/accounts/{account_id}``.

The direct holdings and every pie count together."""

from datetime import date, timedelta
from functools import lru_cache
from typing import TYPE_CHECKING, Annotated, Any, Literal

from equicast import AccountHistory
from fastapi import APIRouter, Depends, HTTPException, Query, status

from equicast_api._routers._v1._ids import AccountId
from equicast_api._routers._v1._market._common import Market
from equicast_api._routers._v1._users._accounts._day_pricing import _day_priced
from equicast_api._routers._v1._users._accounts._pie_pricing import _priced
from equicast_api._routers._v1._users._accounts._valuation import PreviousClose, Valued
from equicast_api._schemas._v1 import (
    PieHistoryResponse,
    PieIntradayResponse,
    PieSummaryResponse,
)
from equicast_api._sessions import CurrentSession, Equi

if TYPE_CHECKING:
    from pathlib import Path

    from equicast import MarketSearch, Valuer
    from equicast.pies import Point

router = APIRouter(prefix="/users/me/accounts/{account_id}", tags=["accounts"])

ERRORS: dict[int | str, dict[str, Any]] = {
    status.HTTP_404_NOT_FOUND: {"description": "No such account."},
    status.HTTP_502_BAD_GATEWAY: {"description": "The market data vendor could not be reached."},
}


@lru_cache
def _history_at(path: Path) -> AccountHistory:
    return AccountHistory(path)


def _get_account_history(equicast: Equi) -> AccountHistory:
    """Return the account history reader for the equiCast database in use."""
    return _history_at(equicast.path)


Histories = Annotated[AccountHistory, Depends(_get_account_history)]


def _points(
    histories: AccountHistory,
    market: MarketSearch,
    valued: Valuer,
    ids: tuple[int, int],
    interval: str | None,
) -> list[Point]:
    from equicast import NotFoundError, UnknownAccountError
    from equicast.errors import MarketDataError
    from equicast.imports import OPENING_DATE
    from equicast.pies import build_value_series, first_trade_date

    try:
        steps = histories.steps(*ids)
        fallback = (date.today() - timedelta(days=365)).isoformat()
        start = first_trade_date(steps, OPENING_DATE) or fallback
        return build_value_series(steps, _priced(market, valued, steps, interval), start)
    except (UnknownAccountError, NotFoundError) as exc:
        raise HTTPException(status.HTTP_404_NOT_FOUND, detail=str(exc)) from exc
    except MarketDataError as exc:
        raise HTTPException(status.HTTP_502_BAD_GATEWAY, detail=str(exc)) from exc


@router.get("/value-history", summary="Get an account's value over time", responses=ERRORS)
def get_account_value_history(
    account_id: AccountId,
    session: CurrentSession,
    histories: Histories,
    market: Market,
    valued: Valued,
) -> PieHistoryResponse:
    """Return the account's worth and cost on each trading day from its first trade, oldest first.

    Each day values the shares the account held then at that day's close and exchange rate, in
    the user's currency. A symbol with no known price or rate is left out of the worth, not of
    the cost.
    """
    points = _points(histories, market, valued, (session.user.id, account_id), None)
    values = [p.value for p in points]
    return PieHistoryResponse(
        dates=[p.key for p in points],
        open=values,
        high=values,
        low=values,
        close=values,
        invested=[p.invested for p in points],
    )


@router.get(
    "/value-history/intraday",
    summary="Get an account's value over time, intraday",
    responses=ERRORS,
)
def get_account_intraday_value(
    account_id: AccountId,
    session: CurrentSession,
    histories: Histories,
    market: Market,
    valued: Valued,
    interval: Annotated[
        Literal["1h", "5m"],
        Query(description="Bar size: hourly for six months, or five-minute for 60 days."),
    ] = "1h",
) -> PieIntradayResponse:
    """Return the account's worth at each intraday bar the vendor has, oldest first."""
    points = _points(histories, market, valued, (session.user.id, account_id), interval)
    values = [p.value for p in points]
    return PieIntradayResponse(
        times=[p.key for p in points],
        open=values,
        high=values,
        low=values,
        close=values,
        invested=[p.invested for p in points],
    )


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
    from equicast import NotFoundError, UnknownAccountError
    from equicast.errors import MarketDataError
    from equicast.pies import day_change

    try:
        steps = histories.steps(session.user.id, account_id)
        realised = histories.realised(session.user.id, account_id)
        change, before = day_change(steps, _day_priced(valued, previous_of, steps))
    except (UnknownAccountError, NotFoundError) as exc:
        raise HTTPException(status.HTTP_404_NOT_FOUND, detail=str(exc)) from exc
    except MarketDataError as exc:
        raise HTTPException(status.HTTP_502_BAD_GATEWAY, detail=str(exc)) from exc
    return PieSummaryResponse(
        realised=realised,
        today_change=change if before else None,
        today_pct=change / before * 100 if before else None,
    )
