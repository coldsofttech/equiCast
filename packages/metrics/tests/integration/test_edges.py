"""Thresholds and thin histories, run through the public API."""

from datetime import date, timedelta

import pytest
from equicast_market import PriceBar

from equicast_metrics import (
    CAGR,
    AnnualizedVolatility,
    BuySellPressure,
    DividendFrequency,
    MaxDrawdown,
    SharpeRatio,
    TrailingRange,
)


def bar(offset: int, close: float = 100.0, volume: float = 1_000.0) -> PriceBar:
    """A bar that closes near the top of its range, so volume counts as buying."""
    day = date(2026, 1, 1) + timedelta(days=offset)
    return PriceBar(day, close, close * 1.001, close * 0.98, close, volume)


def with_volume_on(days: int, of: int) -> list[PriceBar]:
    return [bar(i, volume=1_000.0 if i < days else 0.0) for i in range(of)]


def test_pressure_is_measured_when_exactly_half_the_days_report_volume() -> None:
    assert BuySellPressure().calculate(with_volume_on(5, of=10)) == (1.0, 0.0)


def test_pressure_is_none_when_fewer_than_half_the_days_report_volume() -> None:
    assert BuySellPressure().calculate(with_volume_on(4, of=10)) is None


@pytest.mark.parametrize(
    ("payments", "name"),
    [(3, "Quarterly"), (9, "Quarterly"), (10, "Monthly")],
)
def test_dividend_frequency_at_the_cut_offs(payments: int, name: str) -> None:
    assert DividendFrequency().calculate(payments) == name


def test_a_higher_risk_free_rate_lowers_the_sharpe_ratio() -> None:
    bars = [bar(i, close=100 + i + (i % 2) * 3) for i in range(100)]

    without = SharpeRatio().calculate(bars)
    with_rate = SharpeRatio(risk_free_rate=0.05).calculate(bars)

    assert without is not None
    assert with_rate is not None
    assert with_rate < without


def test_an_empty_history_gives_none_for_every_figure() -> None:
    assert CAGR(1).calculate([]) is None
    assert AnnualizedVolatility().calculate([]) is None
    assert SharpeRatio().calculate([]) is None
    assert MaxDrawdown().calculate([]) is None
    assert TrailingRange().calculate([]) is None
    assert BuySellPressure().calculate([]) is None


def test_one_bar_gives_only_the_figures_it_can_support() -> None:
    bars = [bar(0)]

    assert CAGR(1).calculate(bars) is None
    assert AnnualizedVolatility().calculate(bars) is None
    assert SharpeRatio().calculate(bars) is None
    assert MaxDrawdown().calculate(bars) == 0.0
    assert TrailingRange().calculate(bars) == (bars[0].low, bars[0].high)
    assert BuySellPressure().calculate(bars) == (1.0, 0.0)
