"""Trades of a holding, served under
``/api/v1/users/me/accounts/{account_id}/holdings/{ticker}/transactions``."""

from typing import TYPE_CHECKING, Annotated, Any, Literal

from fastapi import APIRouter, HTTPException, Query, status

from equicast_api._routers._v1._ids import AccountId
from equicast_api._routers._v1._users._accounts._valuation import Valued
from equicast_api._schemas._v1._users._accounts._transactions import (
    TransactionCreated,
    TransactionOriginalResponse,
    TransactionPageResponse,
    TransactionResponse,
    TransactionWrite,
)
from equicast_api._sessions import CurrentSession

if TYPE_CHECKING:
    from equicast import Transaction

router = APIRouter(
    prefix="/users/me/accounts/{account_id}/holdings/{ticker}/transactions",
    tags=["transactions"],
)

ERRORS: dict[int | str, dict[str, Any]] = {
    status.HTTP_404_NOT_FOUND: {"description": "No such account or transaction."},
    status.HTTP_422_UNPROCESSABLE_CONTENT: {"description": "Invalid transaction details."},
}

SortKey = Literal[
    "date", "side", "quantity", "price", "fx_rate", "cost_price", "total_value", "balance"
]


def _response(item: Transaction) -> TransactionResponse:
    return TransactionResponse(
        id=item.id,
        ticker=item.ticker,
        trade_date=item.trade_date,
        side=item.side,
        quantity=item.quantity,
        price=item.price,
        currency=item.currency,
        fx_rate=item.fx_rate,
        cost_price=item.cost_price,
        total_value=item.quantity * item.cost_price,
        pie_id=item.pie_id,
        pie_name=item.pie_name,
        opening=item.opening,
        balance=item.balance,
        realised=item.realised,
        edited_at=item.edited_at,
        original=TransactionOriginalResponse(**vars(item.original)) if item.original else None,
    )


def _fail(exc: Exception) -> HTTPException:
    from equicast import NotFoundError

    code = (
        status.HTTP_404_NOT_FOUND
        if isinstance(exc, NotFoundError)
        else status.HTTP_422_UNPROCESSABLE_CONTENT
    )
    return HTTPException(code, detail=str(exc))


@router.get("", summary="List a holding's transactions", responses=ERRORS)
def list_transactions(
    account_id: AccountId,
    ticker: str,
    session: CurrentSession,
    page: Annotated[int, Query(ge=1)] = 1,
    size: Annotated[int, Query(ge=1, le=100)] = 5,
    side: Annotated[Literal["BUY", "SELL"] | None, Query(description="Only this side.")] = None,
    sort: Annotated[SortKey, Query(description="The column to order by.")] = "date",
    ascending: Annotated[bool, Query(description="Oldest or smallest first.")] = False,
) -> TransactionPageResponse:
    """List the holding's trades, newest first by default, in the account and its pies."""
    from equicast import NotFoundError

    try:
        found = session.transactions.for_holding(
            account_id, ticker, page, size, side, sort, ascending
        )
    except NotFoundError as exc:
        raise _fail(exc) from exc
    return TransactionPageResponse(total=found.total, items=[_response(i) for i in found.items])


@router.post("", summary="Add a transaction", status_code=status.HTTP_201_CREATED, responses=ERRORS)
def add_transaction(
    account_id: AccountId,
    ticker: str,
    body: TransactionWrite,
    session: CurrentSession,
    valuer: Valued,
) -> TransactionCreated:
    """Record a buy or sell and bring the holding's quantity and average price up to date.

    The price is in the currency the listing quotes, so pence for a `GBp` listing.
    """
    from equicast import NotFoundError, ValidationError

    try:
        new_id = session.transactions.add(
            account_id,
            ticker,
            body.trade_date,
            body.side,
            body.quantity,
            body.price,
            body.fx_rate,
            body.pie_id,
            valuer.quoted_currency(ticker),
        )
    except (NotFoundError, ValidationError) as exc:
        raise _fail(exc) from exc
    return TransactionCreated(id=new_id)


@router.put("/{transaction_id}", summary="Change a transaction", responses=ERRORS)
def change_transaction(
    account_id: AccountId,
    ticker: str,
    transaction_id: int,
    body: TransactionWrite,
    session: CurrentSession,
    valuer: Valued,
) -> None:
    """Change a trade; its earlier values are kept for audit.

    The price is in the currency the trade was recorded in, or else the listing's. Send `pie_id`
    to move the trade to a pie, or 0 for the account; leave it out to keep it where it is.
    """
    from equicast import NotFoundError, ValidationError

    try:
        session.transactions.update(
            account_id,
            ticker,
            transaction_id,
            body.trade_date,
            body.side,
            body.quantity,
            body.price,
            body.fx_rate,
            valuer.quoted_currency(ticker),
            body.pie_id if "pie_id" in body.model_fields_set else None,
        )
    except (NotFoundError, ValidationError) as exc:
        raise _fail(exc) from exc


@router.delete(
    "/{transaction_id}",
    summary="Delete a transaction",
    status_code=status.HTTP_204_NO_CONTENT,
    responses=ERRORS,
)
def delete_transaction(
    account_id: AccountId,
    ticker: str,
    transaction_id: int,
    session: CurrentSession,
) -> None:
    """Delete a trade; it is kept for audit but no longer counts."""
    from equicast import NotFoundError, ValidationError

    try:
        session.transactions.delete(account_id, ticker, transaction_id)
    except (NotFoundError, ValidationError) as exc:
        raise _fail(exc) from exc
