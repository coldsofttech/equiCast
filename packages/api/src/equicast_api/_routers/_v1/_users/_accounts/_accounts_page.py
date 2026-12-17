"""One page of the user's accounts, served under ``/api/v1/users/me/accounts/page``."""

from typing import Annotated

from fastapi import APIRouter, Query, Response

from equicast_api._routers._v1._users._accounts._account_view import _valued
from equicast_api._routers._v1._users._accounts._prefetch_history import HistoryQueue
from equicast_api._routers._v1._users._accounts._valuation import StoredValued
from equicast_api._schemas._v1 import AccountPageResponse
from equicast_api._sessions import CurrentSession

router = APIRouter(prefix="/users/me/accounts", tags=["accounts"])


@router.get(
    "/page",
    summary="List one page of accounts",
    description=(
        "Return one page of the user's accounts, oldest first, with what their holdings and pies "
        "are worth, and how many accounts there are in all. Only the accounts on the page are "
        "valued. The `Server-Timing` header breaks the time down into `db`, `warm` (live prices) "
        "and `build` (the response)."
    ),
)
def list_accounts_page(
    session: CurrentSession,
    valuer: StoredValued,
    response: Response,
    queue: HistoryQueue,
    page: Annotated[int, Query(ge=1, description="The page to return, from 1.")] = 1,
    size: Annotated[int, Query(ge=1, le=100, description="Accounts per page.")] = 5,
) -> AccountPageResponse:
    """Return one page of the user's accounts, valued, and the total count."""
    accounts = session.accounts.list()
    start = (page - 1) * size
    shown = accounts[start : start + size]
    items = _valued(shown, session, valuer, queue, response, "accounts page")
    return AccountPageResponse(total=len(accounts), items=items)
