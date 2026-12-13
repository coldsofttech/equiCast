"""A trade as read from the database."""

from __future__ import annotations

from typing import TYPE_CHECKING, NamedTuple

if TYPE_CHECKING:
    pass


class _TradeOriginal(NamedTuple):
    """What a trade was before it was first edited."""

    trade_date: str
    side: str
    quantity: float
    price: float
    fx_rate: float | None


class _TradeRow(NamedTuple):
    """One trade of a holding, or its opening balance when no trades were recorded.

    An opening balance has a negative ``id``: ``-(pie_id + 1)``, ``-1`` for the account itself.
    """

    id: int
    pie_id: int
    pie_name: str
    ticker: str
    trade_date: str
    side: str
    quantity: float
    price: float
    currency: str
    fx_rate: float | None
    cost_price: float
    edited_at: str | None
    original: _TradeOriginal | None
    opening: bool
    balance: float = 0.0
    realised: float | None = None


class _Change(NamedTuple):
    """The values of a trade as the user gives them."""

    trade_date: str
    side: str
    quantity: float
    price: float
    fx_rate: float | None
    #: The currency the listing quotes in, when the caller knows it.
    currency: str | None = None
    #: Where an edit moves the trade: a pie, 0 for the account, ``None`` to leave it.
    pie_id: int | None = None


def _cost(change: _Change, currency: str, fees: float) -> float:
    """Return a share's cost in the default currency, as ``equicast._imports.cost_price`` does."""
    from equicast._imports import split_currency

    cost = change.price / split_currency(currency)[1] * (change.fx_rate or 1.0)
    if change.side == "BUY" and change.quantity:
        cost += fees / change.quantity
    return cost


def _opening_date() -> str:
    from equicast._imports import OPENING_DATE

    return OPENING_DATE
