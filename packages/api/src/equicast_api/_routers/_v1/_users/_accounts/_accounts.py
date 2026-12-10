"""Investment accounts (ISA, GIA and so on), served under ``/api/v1/users/me/accounts``."""

from fastapi import APIRouter, HTTPException, status

from equicast_api._routers._v1._ids import AccountId
from equicast_api._routers._v1._users._accounts._account_view import (
    _ACCOUNT_ERRORS,
    _CREATE_ERRORS,
    _UPDATE_ERRORS,
    _response,
)
from equicast_api._routers._v1._users._accounts._holdings import _response as _holding_response
from equicast_api._routers._v1._users._accounts._valuation import Valued
from equicast_api._schemas._v1 import AccountCreate, AccountDetailResponse, AccountResponse
from equicast_api._schemas._v1._users._accounts._accounts import (
    AccountPieResponse,
    PiePositionResponse,
)
from equicast_api._sessions import CurrentSession

router = APIRouter(prefix="/users/me/accounts", tags=["accounts"])


@router.get("", summary="List accounts")
def list_accounts(session: CurrentSession, valuer: Valued) -> list[AccountResponse]:
    """Return the user's accounts, oldest first, with what their holdings and pies are worth."""
    return [_response(account, session, valuer) for account in session.accounts.list()]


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


@router.get("/{account_id}", summary="Get an account", responses=_ACCOUNT_ERRORS)
def get_account(
    account_id: AccountId, session: CurrentSession, valuer: Valued
) -> AccountDetailResponse:
    """Return one account with its direct holdings and its pies (each with its holdings), valued.

    The account's totals cover the direct holdings and the pies together.
    """
    from equicast import NotFoundError, UnknownAccountError, total_of

    try:
        account = session.accounts.get(account_id)
        held = session.holdings.list(account_id)
        pie_list = session.pies.list(account_id)
        pie_holdings = {pie.id: session.pies.holdings(account_id, pie.id) for pie in pie_list}
    except (UnknownAccountError, NotFoundError) as exc:
        raise HTTPException(status.HTTP_404_NOT_FOUND, detail=str(exc)) from exc
    valuer.warm(
        [h.ticker for h in held] + [p.symbol for items in pie_holdings.values() for p in items]
    )
    pie_responses: list[AccountPieResponse] = []
    values = [valuer.value(holding) for holding in held]
    for pie in pie_list:
        positions = [
            (item, valuer.position(item.symbol, item.quantity, item.average_price))
            for item in pie_holdings[pie.id]
        ]
        total = total_of(valued for _, valued in positions)
        values.extend(valued for _, valued in positions)
        pie_responses.append(
            AccountPieResponse(
                id=pie.id,
                name=pie.name,
                description=pie.description,
                icon=pie.icon,
                value=total.value,
                cost=total.cost,
                profit=total.profit,
                profit_pct=total.profit_pct,
                holdings=[
                    PiePositionResponse(
                        symbol=item.symbol,
                        quantity=item.quantity,
                        average_price=item.average_price,
                        price=valued.price,
                        value=valued.value,
                        profit=valued.profit,
                        profit_pct=valued.profit_pct,
                    )
                    for item, valued in positions
                ],
            )
        )
    total = total_of(values)
    base = _response(account)
    return AccountDetailResponse(
        **{
            **base.model_dump(),
            "value": total.value,
            "cost": total.cost,
            "profit": total.profit,
            "profit_pct": total.profit_pct,
            "holdings_count": len(held) + sum(len(p.holdings) for p in pie_responses),
            "pies_count": len(pie_responses),
            "unpriced_count": sum(v.price is None for v in values),
        },
        holdings=[_holding_response(holding, valuer) for holding in held],
        pies=pie_responses,
    )


@router.put("/{account_id}", summary="Change an account", responses=_UPDATE_ERRORS)
def update_account(
    account_id: AccountId, body: AccountCreate, session: CurrentSession
) -> AccountResponse:
    """Replace an account's details. Refused if another account already has the name."""
    from equicast import AccountExistsError, UnknownAccountError

    try:
        account = session.accounts.update(
            account_id,
            body.name,
            body.account_type,
            body.description,
            body.vendor,
            body.icon,
        )
    except UnknownAccountError as exc:
        raise HTTPException(status.HTTP_404_NOT_FOUND, detail=str(exc)) from exc
    except AccountExistsError as exc:
        raise HTTPException(status.HTTP_409_CONFLICT, detail=str(exc)) from exc
    except ValueError as exc:
        raise HTTPException(status.HTTP_422_UNPROCESSABLE_CONTENT, detail=str(exc)) from exc
    return _response(account)


@router.delete(
    "/{account_id}",
    summary="Delete an account",
    status_code=status.HTTP_204_NO_CONTENT,
    responses=_ACCOUNT_ERRORS,
)
def delete_account(account_id: AccountId, session: CurrentSession) -> None:
    """Permanently remove an account."""
    from equicast import UnknownAccountError

    try:
        session.accounts.delete(account_id)
    except UnknownAccountError as exc:
        raise HTTPException(status.HTTP_404_NOT_FOUND, detail=str(exc)) from exc
