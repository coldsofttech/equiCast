"""Account responses and the error statuses the account routes document."""

from typing import TYPE_CHECKING, Any

from fastapi import status

if TYPE_CHECKING:
    from equicast import Account, Session, Valuer

    from equicast_api._schemas._v1 import AccountResponse

_CREATE_ERRORS: dict[int | str, dict[str, Any]] = {
    status.HTTP_409_CONFLICT: {"description": "The user already has an account with this name."},
    status.HTTP_422_UNPROCESSABLE_CONTENT: {"description": "Invalid account details."},
}

_ACCOUNT_ERRORS: dict[int | str, dict[str, Any]] = {
    status.HTTP_404_NOT_FOUND: {"description": "No such account."},
}
_UPDATE_ERRORS: dict[int | str, dict[str, Any]] = {
    **_ACCOUNT_ERRORS,
    status.HTTP_409_CONFLICT: {"description": "The user already has an account with this name."},
    status.HTTP_422_UNPROCESSABLE_CONTENT: {"description": "Invalid account details."},
}


def _response(
    account: Account, session: Session | None = None, valuer: Valuer | None = None
) -> AccountResponse:
    """Describe the account, with its holdings' (and pies') worth when a valuer is given."""
    from equicast import total_of

    from equicast_api._schemas._v1 import AccountResponse

    held = session.holdings.list(account.id) if session and valuer else []
    pie_list = session.pies.list(account.id) if session and valuer else []
    pie_items = (
        [item for pie in pie_list for item in session.pies.holdings(account.id, pie.id)]
        if session
        else []
    )
    if valuer:
        valuer.warm([h.ticker for h in held] + [item.symbol for item in pie_items])
    values = (
        [valuer.value(holding) for holding in held]
        + [valuer.position(i.symbol, i.quantity, i.average_price) for i in pie_items]
        if valuer
        else []
    )
    total = total_of(values) if valuer else None
    figures: dict[str, Any] = {}
    if total:
        figures = {
            "value": total.value,
            "cost": total.cost,
            "profit": total.profit,
            "profit_pct": total.profit_pct,
            "holdings_count": len(held) + len(pie_items),
            "pies_count": len(pie_list),
            "unpriced_count": sum(v.price is None for v in values),
        }
    return AccountResponse(
        id=account.id,
        name=account.name,
        description=account.description,
        account_type=account.account_type,
        vendor=account.vendor,
        icon=account.icon,
        **figures,
    )
