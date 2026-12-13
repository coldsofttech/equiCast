"""Trades of every holding in an account or a pie, served under
``/api/v1/users/me/accounts/{account_id}/transactions`` and
``/api/v1/users/me/accounts/{account_id}/pies/{pie_id}/transactions``."""

from typing import Annotated, Literal

from fastapi import APIRouter, Query

from equicast_api._routers._v1._ids import AccountId, PieId
from equicast_api._routers._v1._users._accounts._transactions import (
    ERRORS,
    SortKey,
    _fail,
    _response,
)
from equicast_api._schemas._v1._users._accounts._transactions import TransactionPageResponse
from equicast_api._sessions import CurrentSession

router = APIRouter(prefix="/users/me/accounts/{account_id}", tags=["transactions"])

_Page = Annotated[int, Query(ge=1)]
_Size = Annotated[int, Query(ge=1, le=100)]
_Side = Annotated[Literal["BUY", "SELL"] | None, Query(description="Only this side.")]
Sort = Annotated[SortKey, Query(description="The column to order by.")]
_Ascending = Annotated[bool, Query(description="Oldest or smallest first.")]


def _page(
    session: CurrentSession,
    account_id: int,
    pie_id: int | None,
    page: int,
    size: int,
    side: str | None,
    sort: str,
    ascending: bool,
) -> TransactionPageResponse:
    from equicast import NotFoundError

    try:
        found = session.transactions.for_scope(
            account_id, pie_id, page, size, side, sort, ascending
        )
    except NotFoundError as exc:
        raise _fail(exc) from exc
    return TransactionPageResponse(total=found.total, items=[_response(i) for i in found.items])


@router.get("/transactions", summary="List an account's transactions", responses=ERRORS)
def list_account_transactions(
    account_id: AccountId,
    session: CurrentSession,
    page: _Page = 1,
    size: _Size = 5,
    side: _Side = None,
    sort: Sort = "date",
    ascending: _Ascending = False,
) -> TransactionPageResponse:
    """List the trades of every holding in the account and its pies, newest first by default."""
    return _page(session, account_id, None, page, size, side, sort, ascending)


@router.get("/pies/{pie_id}/transactions", summary="List a pie's transactions", responses=ERRORS)
def list_pie_transactions(
    account_id: AccountId,
    pie_id: PieId,
    session: CurrentSession,
    page: _Page = 1,
    size: _Size = 5,
    side: _Side = None,
    sort: Sort = "date",
    ascending: _Ascending = False,
) -> TransactionPageResponse:
    """List the trades of every holding in the pie, newest first by default."""
    return _page(session, account_id, pie_id, page, size, side, sort, ascending)
