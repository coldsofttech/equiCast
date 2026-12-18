"""The account detail response: direct holdings and pies, valued."""

from __future__ import annotations

from typing import TYPE_CHECKING

from equicast_api._routers._v1._users._accounts._unpriced import unpriced_count

if TYPE_CHECKING:
    from equicast import Account, Holding, Pie, PieHolding, Valuer

    from equicast_api._schemas._v1 import AccountDetailResponse


def _detail(
    account: Account,
    held: list[Holding],
    pie_list: list[Pie],
    pie_holdings: dict[int, list[PieHolding]],
    valuer: Valuer,
) -> AccountDetailResponse:
    """Describe the account with its holdings and pies; totals cover both together."""
    from equicast import total_of

    from equicast_api._routers._v1._users._accounts._account_view import _response
    from equicast_api._routers._v1._users._accounts._holdings import _response as _holding_response
    from equicast_api._schemas._v1 import AccountDetailResponse
    from equicast_api._schemas._v1._users._accounts._accounts import (
        AccountPieResponse,
        PiePositionResponse,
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
            "unpriced_count": unpriced_count(held, values),
        },
        holdings=[_holding_response(holding, valuer) for holding in held],
        pies=pie_responses,
    )
