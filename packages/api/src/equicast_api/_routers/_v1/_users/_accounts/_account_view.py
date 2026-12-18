"""Account responses and the error statuses the account routes document."""

from __future__ import annotations

from dataclasses import dataclass
from typing import TYPE_CHECKING, Any

from fastapi import status

from equicast_api._routers._v1._users._accounts._unpriced import unpriced_count

if TYPE_CHECKING:
    from collections.abc import Callable

    from equicast import Account, Holding, Pie, PieHolding, Session, Valuation, Valuer
    from fastapi import Response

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


@dataclass
class _Loaded:
    """What an account holds, read from the database."""

    held: list[Holding]
    pies: list[Pie]
    pie_items: list[PieHolding]

    @property
    def tickers(self) -> list[str]:
        """Return every symbol held, directly or in a pie."""
        return [h.ticker for h in self.held] + [i.symbol for i in self.pie_items]


def _load(account: Account, session: Session) -> _Loaded:
    """Read an account's holdings, pies and pie holdings."""
    pies = session.pies.list(account.id)
    items = [i for in_pie in session.pies.holdings_by_pie(account.id).values() for i in in_pie]
    return _Loaded(session.holdings.list(account.id), pies, items)


def _values_of(loaded: _Loaded, valuer: Valuer) -> list[Valuation]:
    """Value the direct holdings first, then the pies' positions."""
    return [valuer.value(holding) for holding in loaded.held] + [
        valuer.position(i.symbol, i.quantity, i.average_price) for i in loaded.pie_items
    ]


def _valued(
    accounts: list[Account],
    session: Session,
    valuer: Valuer,
    queue: Callable[[list[str]], None],
    response: Response,
    label: str,
) -> list[AccountResponse]:
    """Value these accounts, timing the steps, and queue their holdings' price history."""
    from equicast_api._routers._v1._users._accounts._timing import _Timings

    timings = _Timings()
    with timings.measure("db"):
        loaded = [(account, _load(account, session)) for account in accounts]
    with timings.measure("warm"):
        tickers = [ticker for _, found in loaded for ticker in found.tickers]
        valuer.warm(tickers)
    queue(list(dict.fromkeys(tickers)))
    with timings.measure("build"):
        result = [_response(account, found, valuer) for account, found in loaded]
    timings.apply(response, label)
    return result


def _response(
    account: Account, loaded: _Loaded | None = None, valuer: Valuer | None = None
) -> AccountResponse:
    """Describe the account, with its holdings' (and pies') worth when a valuer is given.

    The valuer should already be warmed with the symbols of every account it will value.
    """
    from equicast import total_of

    from equicast_api._schemas._v1 import AccountResponse

    held = loaded.held if loaded else []
    pie_list = loaded.pies if loaded else []
    pie_items = loaded.pie_items if loaded else []
    values = _values_of(loaded, valuer) if loaded and valuer else []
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
            "unpriced_count": unpriced_count(held, values),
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
