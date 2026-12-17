"""Best, worst and weights across holdings and pies, from a stub valuer."""

from types import SimpleNamespace
from typing import Any

import pytest
from equicast import Valuation

from equicast_api._routers._v1._users._accounts._account_metrics_view import _details, _metrics


class Valuer:
    """Prices in pounds; a symbol not in ``prices`` is unpriced and valued at cost."""

    def __init__(self, prices: dict[str, float]) -> None:
        self.prices = prices

    def position(self, symbol: str, quantity: float, average_price: float) -> Valuation:
        cost = quantity * average_price
        price = self.prices.get(symbol)
        return (
            Valuation(cost, cost, None)
            if price is None
            else Valuation(cost, quantity * price, price)
        )

    def value(self, holding: Any) -> Valuation:
        return self.position(holding.ticker, holding.quantity, holding.average_price)


def hold(ticker: str, quantity: float, average: float) -> Any:
    return SimpleNamespace(ticker=ticker, quantity=quantity, average_price=average)


def item(symbol: str, quantity: float, average: float) -> Any:
    return SimpleNamespace(symbol=symbol, quantity=quantity, average_price=average)


def test_a_symbol_in_a_pie_and_held_directly_counts_once() -> None:
    valuer: Any = Valuer({"A": 12.0})
    body = _metrics([hold("A", 1, 10)], [item("A", 1, 10)], valuer)
    assert body.holdings_count == 1
    assert (body.value, body.invested) == (24.0, 20.0)


def test_best_and_worst_rank_by_return() -> None:
    valuer: Any = Valuer({"A": 15.0, "B": 5.0, "C": 11.0})
    held = [hold("A", 1, 10), hold("B", 1, 10), hold("C", 1, 10)]
    body = _details(held, [], {}, valuer, 0.0)
    assert (body.best.name, body.best.pct) == ("A", pytest.approx(50.0))  # type: ignore[union-attr]
    assert (body.worst.name, body.worst.pct) == ("B", pytest.approx(-50.0))  # type: ignore[union-attr]


def test_pies_are_ranked_by_their_own_return() -> None:
    valuer: Any = Valuer({"A": 20.0, "B": 5.0})
    pies: Any = [SimpleNamespace(id=1, name="Up"), SimpleNamespace(id=2, name="Down")]
    items = {1: [item("A", 1, 10)], 2: [item("B", 1, 10)]}
    body = _details([], pies, items, valuer, 3.0)
    assert (body.best_pie.name, body.worst_pie.name) == ("Up", "Down")  # type: ignore[union-attr]
    assert (body.pies_count, body.direct_count, body.realised) == (2, 0, 3.0)


def test_the_top_weight_is_the_largest_share_of_value() -> None:
    valuer: Any = Valuer({"A": 30.0, "B": 10.0})
    body = _details([hold("A", 1, 10), hold("B", 1, 10)], [], {}, valuer, 0.0)
    assert (body.top_weight.name, body.top_weight.pct) == ("A", pytest.approx(75.0))  # type: ignore[union-attr]
