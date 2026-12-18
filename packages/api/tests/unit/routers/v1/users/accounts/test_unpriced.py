"""Tests for counting the positions that still wait for a price."""

from equicast import Valuation

from equicast_api._routers._v1._users._accounts._unpriced import unpriced_count


class _Held:
    def __init__(self, delisted: bool) -> None:
        self.delisted = delisted


def test_a_position_without_a_price_is_counted() -> None:
    assert unpriced_count([_Held(False)], [Valuation(1.0, 1.0, None)]) == 1  # type: ignore[list-item]


def test_a_delisted_holding_is_not_waited_for() -> None:
    values = [Valuation(1.0, 1.0, None), Valuation(1.0, 1.0, None)]
    assert unpriced_count([_Held(True), _Held(False)], values) == 1  # type: ignore[list-item]


def test_a_pie_position_after_the_holdings_is_counted() -> None:
    values = [Valuation(1.0, 1.0, 2.0), Valuation(1.0, 1.0, None)]
    assert unpriced_count([_Held(True)], values) == 1  # type: ignore[list-item]
