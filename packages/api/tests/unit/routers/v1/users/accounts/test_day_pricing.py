"""Today's change from live quotes, with no price history."""

from types import SimpleNamespace
from typing import Any

import pytest
from equicast.pies import day_change

from equicast_api._routers._v1._users._accounts._day_pricing import _day_priced


class Valuer:
    """A valuer in pounds that answers from ``quoted`` currencies and ``prices`` in pounds."""

    currency = "GBP"

    def __init__(self, quoted: dict[str, str], prices: dict[str, float]) -> None:
        self.quoted, self.prices = quoted, prices
        self.warmed: list[str] = []

    def warm(self, symbols: list[str]) -> None:
        self.warmed = list(symbols)

    def quoted_currency(self, symbol: str) -> str | None:
        return self.quoted.get(symbol)

    def price(self, symbol: str) -> float | None:
        return self.prices.get(symbol)


def steps(**shares: float) -> Any:
    return {symbol: [SimpleNamespace(shares=count)] for symbol, count in shares.items()}


def test_a_pound_symbol_changes_by_its_move_since_the_previous_close() -> None:
    valued: Any = Valuer({"AAA": "GBP"}, {"AAA": 12.0})
    found = _day_priced(valued, {"AAA": 10.0}.get, steps(AAA=3))
    assert day_change(steps(AAA=3), found) == pytest.approx((6.0, 30.0))


def test_pence_are_turned_into_pounds() -> None:
    valued: Any = Valuer({"BBB": "GBp"}, {"BBB": 1.2})
    found = _day_priced(valued, {"BBB": 100.0}.get, steps(BBB=10))
    assert day_change(steps(BBB=10), found) == pytest.approx((2.0, 10.0))


def test_a_foreign_symbol_uses_the_previous_rate_for_the_previous_close() -> None:
    valued: Any = Valuer({"CCC": "USD"}, {"CCC": 8.0})
    previous = {"CCC": 10.0, "USDGBP=X": 0.75}
    found = _day_priced(valued, previous.get, steps(CCC=2))
    assert day_change(steps(CCC=2), found) == pytest.approx((2 * 8.0 - 2 * 7.5, 15.0))


def test_a_symbol_missing_a_price_a_previous_close_or_a_rate_adds_nothing() -> None:
    valued: Any = Valuer(
        {"A": "GBP", "B": "GBP", "C": "USD"}, {"A": 5.0, "C": 8.0}
    )  # B has no price
    previous = {"A": None, "B": 4.0, "C": 10.0}  # A has no previous close, no USDGBP=X rate
    found = _day_priced(valued, previous.get, steps(A=1, B=1, C=1))
    assert found == {}


def test_only_symbols_held_now_are_priced() -> None:
    valued: Any = Valuer({"A": "GBP", "SOLD": "GBP"}, {"A": 1.0, "SOLD": 1.0})
    found = _day_priced(valued, {"A": 1.0, "SOLD": 1.0}.get, steps(A=1, SOLD=0))
    assert list(found) == ["A"]
    assert valued.warmed == ["A"]
