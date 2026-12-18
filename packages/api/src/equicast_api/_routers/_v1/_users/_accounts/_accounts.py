"""Investment accounts (ISA, GIA and so on), served under ``/api/v1/users/me/accounts``."""

from typing import Annotated, Literal

from fastapi import APIRouter, BackgroundTasks, HTTPException, Query, Response, status

from equicast_api._routers._v1._ids import AccountId
from equicast_api._routers._v1._market._common import Market
from equicast_api._routers._v1._users._accounts._account_history import Histories
from equicast_api._routers._v1._users._accounts._account_view import (
    _ACCOUNT_ERRORS,
    _CREATE_ERRORS,
    _UPDATE_ERRORS,
    _response,
    _valued,
)
from equicast_api._routers._v1._users._accounts._accounts_today import _with_today
from equicast_api._routers._v1._users._accounts._detail_view import _detail
from equicast_api._routers._v1._users._accounts._details import _vendor_describe
from equicast_api._routers._v1._users._accounts._prefetch_history import HistoryQueue
from equicast_api._routers._v1._users._accounts._timing import _Timings
from equicast_api._routers._v1._users._accounts._valuation import (
    PreviousClose,
    StoredValued,
    Valued,
)
from equicast_api._routers._v1._users._errors import account_errors
from equicast_api._schemas._v1 import (
    AccountCreate,
    AccountDetailResponse,
    AccountInfoResponse,
    AccountResponse,
)
from equicast_api._sessions import CurrentSession

router = APIRouter(prefix="/users/me/accounts", tags=["accounts"])


@router.get(
    "",
    summary="List accounts",
    description=(
        "Return the user's accounts, oldest first, with what their holdings and pies are worth. "
        "The `Server-Timing` header breaks the time down into `db`, `warm` (live prices) and "
        "`build` (the response). The holdings' price history is then downloaded in the background. "
        "With `include=today` each account also carries its change since the previous close "
        "(`today_change` and `today_pct`), from the stored prices; without it both are null."
    ),
)
def list_accounts(
    session: CurrentSession,
    valuer: StoredValued,
    response: Response,
    queue: HistoryQueue,
    histories: Histories,
    previous_of: PreviousClose,
    include: Annotated[
        Literal["today"] | None,
        Query(description="Set to `today` to add each account's change since the previous close."),
    ] = None,
) -> list[AccountResponse]:
    """Return the user's accounts, oldest first, with what their holdings and pies are worth."""
    listed = _valued(session.accounts.list(), session, valuer, queue, response, "list accounts")
    if include == "today":
        return _with_today(listed, session.user.id, histories, valuer, previous_of)
    return listed


@router.post(
    "",
    summary="Create an account",
    status_code=status.HTTP_201_CREATED,
    responses=_CREATE_ERRORS,
)
def create_account(body: AccountCreate, session: CurrentSession) -> AccountResponse:
    """Add an account. Refused if the user already has one with this name."""
    from equicast import AccountExistsError

    try:
        account = session.accounts.create(
            body.name, body.account_type, body.description, body.vendor, body.icon
        )
    except AccountExistsError as exc:
        raise HTTPException(status.HTTP_409_CONFLICT, detail=str(exc)) from exc
    except ValueError as exc:
        raise HTTPException(status.HTTP_422_UNPROCESSABLE_CONTENT, detail=str(exc)) from exc
    return _response(account)


@router.get(
    "/{account_id}/info",
    summary="Get an account's details",
    description=(
        "Return only the account's own details: name, description, type, vendor and icon, and "
        "whether it has any transactions. Nothing is valued and no market data is looked up, so "
        "it answers straight from the database."
    ),
    responses=_ACCOUNT_ERRORS,
)
def get_account_info(
    account_id: AccountId, session: CurrentSession, histories: Histories
) -> AccountInfoResponse:
    """Return one account's name, description, type, vendor and icon."""

    with account_errors():
        account = session.accounts.get(account_id)
    info = AccountInfoResponse.model_validate(account, from_attributes=True)
    info.has_transactions = bool(histories.steps(session.user.id, account_id))
    return info


@router.get(
    "/{account_id}",
    summary="Get an account",
    description=(
        "Return one account with its direct holdings and its pies, valued. The `Server-Timing` "
        "header breaks the time down into `db`, `warm` (live prices) and `build`."
    ),
    responses=_ACCOUNT_ERRORS,
)
def get_account(
    account_id: AccountId,
    session: CurrentSession,
    valuer: Valued,
    response: Response,
    queue: HistoryQueue,
    market: Market,
    background: BackgroundTasks,
) -> AccountDetailResponse:
    """Return one account with its direct holdings and its pies (each with its holdings), valued.

    The account's totals cover the direct holdings and the pies together. A holding saved without
    a name, such as after an import that was closed early, is looked up in the background.
    """

    timings = _Timings()
    with account_errors(), timings.measure("db"):
        account = session.accounts.get(account_id)
        held = session.holdings.list(account_id)
        pie_list = session.pies.list(account_id)
        pie_holdings = session.pies.holdings_by_pie(account_id)
    if any(not h.name for h in held):
        background.add_task(session.holdings.fill_details, account_id, _vendor_describe(market))
    with timings.measure("warm"):
        tickers = [h.ticker for h in held] + [
            p.symbol for items in pie_holdings.values() for p in items
        ]
        valuer.warm(tickers)
    queue(list(dict.fromkeys(tickers)))
    with timings.measure("build"):
        result = _detail(account, held, pie_list, pie_holdings, valuer)
    timings.apply(response, "get account")
    return result


@router.put("/{account_id}", summary="Change an account", responses=_UPDATE_ERRORS)
def update_account(
    account_id: AccountId, body: AccountCreate, session: CurrentSession
) -> AccountResponse:
    """Replace an account's details. Refused if another account already has the name."""
    from equicast import AccountExistsError

    with account_errors(AccountExistsError, invalid=True):
        account = session.accounts.update(
            account_id,
            body.name,
            body.account_type,
            body.description,
            body.vendor,
            body.icon,
        )
    return _response(account)


@router.delete(
    "/{account_id}",
    summary="Delete an account",
    status_code=status.HTTP_204_NO_CONTENT,
    responses=_ACCOUNT_ERRORS,
)
def delete_account(account_id: AccountId, session: CurrentSession) -> None:
    """Permanently remove an account."""

    with account_errors():
        session.accounts.delete(account_id)
