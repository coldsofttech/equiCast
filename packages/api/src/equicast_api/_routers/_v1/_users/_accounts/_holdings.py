"""Holdings kept directly in an account, served under
``/api/v1/users/me/accounts/{account_id}/holdings``."""

from typing import TYPE_CHECKING, Any

from fastapi import APIRouter, status

from equicast_api._routers._v1._ids import AccountId
from equicast_api._routers._v1._market._common import Market, icon_url
from equicast_api._routers._v1._users._accounts._valuation import Valued
from equicast_api._routers._v1._users._errors import account_errors
from equicast_api._schemas._v1 import HoldingCreate, HoldingQuantityResponse, HoldingResponse
from equicast_api._sessions import CurrentSession

if TYPE_CHECKING:
    from equicast import Holding, Valuer

router = APIRouter(prefix="/users/me/accounts/{account_id}/holdings", tags=["holdings"])

ACCOUNT_ERRORS: dict[int | str, dict[str, Any]] = {
    status.HTTP_404_NOT_FOUND: {"description": "No such account."},
}
CREATE_ERRORS: dict[int | str, dict[str, Any]] = {
    **ACCOUNT_ERRORS,
    status.HTTP_409_CONFLICT: {"description": "The account already holds this ticker."},
    status.HTTP_422_UNPROCESSABLE_CONTENT: {"description": "Invalid holding details."},
}


def _response(
    holding: Holding, valuer: Valuer, bought: dict[str, tuple[float, float, str]] | None = None
) -> HoldingResponse:
    valued = valuer.value(holding)
    base = valuer.base(holding, (bought or {}).get(holding.ticker.upper()))
    return HoldingResponse(
        id=holding.id,
        ticker=holding.ticker,
        name=holding.name,
        exchange=holding.exchange,
        instrument_type=holding.instrument_type,
        icon_url=icon_url(holding.website),
        quantity=holding.quantity,
        average_price=holding.average_price,
        currency=holding.currency,
        price=valued.price,
        value=valued.value,
        profit=valued.profit,
        profit_pct=valued.profit_pct,
        base_currency=base.currency if base else "",
        base_price=base.price if base else None,
        base_average_price=base.average_price if base else None,
        base_cost=holding.quantity * base.average_price if base else None,
        base_approximate=base.approximate if base else False,
        delisted=holding.delisted,
    )


@router.get("", summary="List holdings", responses=ACCOUNT_ERRORS)
def list_holdings(
    account_id: AccountId, session: CurrentSession, valuer: Valued, market: Market
) -> list[HoldingResponse]:
    """Return the account's holdings with their latest value and profit, oldest first.

    A holding the market has no usable data for is flagged as delisted and valued at its cost.
    """

    with account_errors():
        held = session.holdings.list(account_id)
        valuer.warm(holding.ticker for holding in held)
        unpriced = [h.ticker for h in held if valuer.value(h).price is None]
        session.holdings.refresh_delisted(account_id, market.history, unpriced)
        held = session.holdings.list(account_id)
        bought = session.holdings.bought(account_id)
        return [_response(holding, valuer, bought) for holding in held]


@router.get("/quantities", summary="List holding quantities", responses=ACCOUNT_ERRORS)
def list_holding_quantities(
    account_id: AccountId, session: CurrentSession
) -> list[HoldingQuantityResponse]:
    """Return each ticker the account holds with its quantity, read from stored data only.

    Nothing is priced and no market data is read, so it answers at once; use it where only the
    amounts held are needed.
    """

    with account_errors():
        return [
            HoldingQuantityResponse(ticker=holding.ticker, quantity=holding.quantity)
            for holding in session.holdings.list(account_id)
        ]


@router.post(
    "",
    summary="Add a holding",
    status_code=status.HTTP_201_CREATED,
    responses=CREATE_ERRORS,
)
def create_holding(
    account_id: AccountId,
    body: HoldingCreate,
    session: CurrentSession,
    valuer: Valued,
) -> HoldingResponse:
    """Add a holding straight to the account. Refused if the account already holds the ticker."""
    from equicast import HoldingExistsError

    with account_errors(HoldingExistsError, invalid=True):
        holding = session.holdings.add(
            account_id,
            body.ticker,
            body.name,
            body.exchange,
            body.instrument_type,
            body.website,
            body.quantity,
            body.average_price,
        )
    from equicast_api._market_sync import request_market_sync

    request_market_sync([holding.ticker])
    return _response(holding, valuer)


@router.delete(
    "/{ticker}",
    summary="Delete a holding",
    status_code=status.HTTP_204_NO_CONTENT,
    responses={
        status.HTTP_404_NOT_FOUND: {"description": "No such account or holding."},
    },
)
def delete_holding(account_id: AccountId, ticker: str, session: CurrentSession) -> None:
    """Remove a holding kept directly in the account, with its trades.

    Positions of the same ticker inside the account's pies are not touched.
    """

    with account_errors():
        session.holdings.remove(account_id, ticker)
