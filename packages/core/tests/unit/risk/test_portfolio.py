from __future__ import annotations

from datetime import date, timedelta
from itertools import accumulate
from operator import mul
from typing import TYPE_CHECKING

from equicast.market import PriceBar
from equicast.risk import RiskPosition, rate_portfolio, risk_insights

if TYPE_CHECKING:
    import pytest

_START = date(2020, 1, 3)


def _bars(factors: list[float]) -> list[PriceBar]:
    closes = accumulate(factors, mul, initial=100.0)
    return [
        PriceBar(_START + timedelta(weeks=week), close, close, close, close, 0.0)
        for week, close in enumerate(closes)
    ]


def _swings(size: float, weeks: int = 200, offset: int = 0) -> list[PriceBar]:
    return _bars(
        [1 + size if (week + offset) % 2 == 0 else 1 / (1 + size) for week in range(weeks)]
    )


def _share(symbol: str, value: float, bars: list[PriceBar]) -> RiskPosition:
    return RiskPosition(symbol, value, bars, "EQUITY")


def test_diversified_rates_below_the_average_of_its_holdings() -> None:
    found = rate_portfolio(
        [_share("A", 50, _swings(0.03)), _share("B", 50, _swings(0.03, offset=1))]
    )
    own = [item.rating.volatility for item in found.holdings]
    assert found.rating.volatility is not None
    assert all(value is not None and found.rating.volatility < value / 2 for value in own)
    assert found.coverage == 100
    assert sum(item.share for item in found.holdings) == 100


def test_low_coverage_is_not_rated() -> None:
    found = rate_portfolio([_share("A", 70, _swings(0.01)), _share("B", 30, [])])
    assert (found.rating.level, found.rating.name) == (None, "Not rated")
    assert found.coverage == 70
    assert [(item.symbol, item.share) for item in found.unrated] == [("B", 30)]


def test_short_history_is_left_out_but_keeps_its_level() -> None:
    found = rate_portfolio([_share("A", 90, _swings(0.01)), _share("B", 10, _swings(0.01, 20))])
    assert found.rating.level is not None
    assert [item.symbol for item in found.unrated] == ["B"]
    assert found.unrated[0].rating.level == 5


def test_account_and_pie_positions_in_one_symbol_are_added_up() -> None:
    bars = _swings(0.01)
    found = rate_portfolio([_share("A", 25, bars), _share("A", 75, bars)])
    assert [(item.symbol, item.value, item.share) for item in found.holdings] == [("A", 100, 100)]


def test_exchange_rates_add_to_the_risk() -> None:
    position = RiskPosition("A", 100, _swings(0.0), "EQUITY", rates=_swings(0.02))
    volatility = rate_portfolio([position]).rating.volatility
    assert volatility is not None
    assert volatility > 10


def test_nothing_to_rate() -> None:
    found = rate_portfolio([])
    assert (found.rating.level, found.coverage, found.holdings) == (None, 0, ())


def test_no_insights_without_the_add_on(monkeypatch: pytest.MonkeyPatch) -> None:
    from equicast._addons import _loader as _addons

    monkeypatch.setattr(_addons, "_load_addons", dict)
    assert risk_insights(rate_portfolio([])) is None
