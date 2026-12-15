"""Turns what the library returns for a pie into the API's response models."""

from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from equicast import MarketSearch, Pie, PieHolding, Valuer

    from equicast_api._schemas._v1 import PieHoldingResponse, PieResponse
    from equicast_api._sessions import CurrentSession


def _response(pie: Pie) -> PieResponse:
    from equicast_api._schemas._v1 import PieResponse

    return PieResponse(id=pie.id, name=pie.name, description=pie.description, icon=pie.icon)


def _holding_response(
    holding: PieHolding, valuer: Valuer, delisted: bool = False
) -> PieHoldingResponse:
    from equicast_api._schemas._v1 import PieHoldingResponse

    base = valuer.base_of(holding.symbol, holding.average_price) if holding.quantity else None
    return PieHoldingResponse(
        symbol=holding.symbol,
        target_pct=holding.target_pct,
        quantity=holding.quantity,
        average_price=holding.average_price,
        price=holding.price,
        value=holding.value,
        actual_pct=holding.actual_pct,
        drift_pct=holding.drift_pct,
        base_currency=base.currency if base else "",
        base_price=base.price if base else None,
        base_average_price=base.average_price if base else None,
        base_cost=holding.quantity * base.average_price if base else None,
        base_approximate=base.approximate if base else False,
        delisted=delisted,
    )


def _holding_responses(
    holdings: list[PieHolding], valuer: Valuer, market: MarketSearch, session: CurrentSession
) -> list[PieHoldingResponse]:
    """Answer each holding, flagging the ones the market has no usable data for.

    Only a holding with no price is looked up, so a pie never fetches a history for a priced one.
    """
    unpriced = [h.symbol for h in holdings if h.price is None]
    flagged = session.holdings.delisted(market.history, unpriced)
    return [_holding_response(h, valuer, h.symbol.upper() in flagged) for h in holdings]
