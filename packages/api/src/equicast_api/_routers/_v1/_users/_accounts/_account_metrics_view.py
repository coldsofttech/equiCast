"""Works out an account's headline figures and its standouts from a valuer."""

from __future__ import annotations

from typing import TYPE_CHECKING

from equicast_api._routers._v1._users._accounts._unpriced import unpriced_count

if TYPE_CHECKING:
    from equicast import Holding, Pie, PieHolding, Valuation, Valuer

    from equicast_api._schemas._v1 import (
        AccountMetricDetailsResponse,
        AccountMetricsResponse,
        MarkResponse,
    )


def _combined(
    held: list[Holding], pie_items: list[PieHolding], valuer: Valuer
) -> dict[str, tuple[float, float, float | None]]:
    """Return each symbol once, as its quantity, cost and value (``None`` until it has a price).

    A symbol held directly and in a pie, or in several pies, has its figures added up.
    """
    merged: dict[str, tuple[float, float, float | None]] = {}
    rows = [(h.ticker, h.quantity, valuer.value(h)) for h in held] + [
        (i.symbol, i.quantity, valuer.position(i.symbol, i.quantity, i.average_price))
        for i in pie_items
    ]
    for symbol, quantity, valued in rows:
        key = symbol.upper()
        was_quantity, was_cost, was_value = merged.get(key, (0.0, 0.0, None))
        value = was_value if valued.price is None else (was_value or 0.0) + valued.value
        merged[key] = (was_quantity + quantity, was_cost + valued.cost, value)
    return merged


def _values(held: list[Holding], pie_items: list[PieHolding], valuer: Valuer) -> list[Valuation]:
    return [valuer.value(h) for h in held] + [
        valuer.position(i.symbol, i.quantity, i.average_price) for i in pie_items
    ]


def _metrics(
    held: list[Holding], pie_items: list[PieHolding], valuer: Valuer
) -> AccountMetricsResponse:
    """Return the account's value, cost, profit, holdings count and income."""
    from equicast import total_of

    from equicast_api._schemas._v1 import AccountMetricsResponse

    values = _values(held, pie_items, valuer)
    total = total_of(values)
    distinct = _combined(held, pie_items, valuer)
    return AccountMetricsResponse(
        value=total.value,
        invested=total.cost,
        profit=total.profit,
        profit_pct=total.profit_pct,
        holdings_count=sum(quantity > 0 for quantity, _, _ in distinct.values()),
        income=0.0,
        unpriced_count=unpriced_count(held, values),
    )


def _marks(returns: list[tuple[str, float]]) -> tuple[MarkResponse | None, MarkResponse | None]:
    """Return the highest and lowest of the named percentages; the lowest needs two or more."""
    from equicast_api._schemas._v1 import MarkResponse

    ranked = sorted(returns, key=lambda item: item[1], reverse=True)
    best = MarkResponse(name=ranked[0][0], pct=ranked[0][1]) if ranked else None
    worst = MarkResponse(name=ranked[-1][0], pct=ranked[-1][1]) if len(ranked) > 1 else None
    return best, worst


def _details(
    held: list[Holding],
    pies: list[Pie],
    pie_items: dict[int, list[PieHolding]],
    valuer: Valuer,
    realised: float,
) -> AccountMetricDetailsResponse:
    """Return the pie and direct counts, the best and worst holding and pie, and realised profit."""
    from equicast import total_of

    from equicast_api._schemas._v1 import AccountMetricDetailsResponse, MarkResponse

    every = [item for items in pie_items.values() for item in items]
    distinct = _combined(held, every, valuer)
    returns = [
        (symbol, (value - cost) / cost * 100)
        for symbol, (_, cost, value) in distinct.items()
        if value is not None and cost > 0
    ]
    best, worst = _marks(returns)
    pie_returns = []
    for pie in pies:
        total = total_of(
            valuer.position(i.symbol, i.quantity, i.average_price) for i in pie_items[pie.id]
        )
        if total.cost > 0:
            pie_returns.append((pie.name, total.profit / total.cost * 100))
    best_pie, worst_pie = _marks(pie_returns)
    priced = {s: v for s, (_, _, v) in distinct.items() if v is not None}
    total_value = sum(priced.values())
    top = max(priced.items(), key=lambda item: item[1], default=None)
    values = _values(held, every, valuer)
    return AccountMetricDetailsResponse(
        pies_count=len(pies),
        direct_count=len(held),
        best=best,
        worst=worst,
        best_pie=best_pie,
        worst_pie=worst_pie,
        top_weight=(
            MarkResponse(name=top[0], pct=top[1] / total_value * 100)
            if top and total_value > 0
            else None
        ),
        realised=realised,
        unrealised=total_of(values).profit,
        unpriced_count=unpriced_count(held, values),
    )
