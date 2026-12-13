import itertools
import math
import statistics
from datetime import date, timedelta

import pytest

from equicast.errors._metrics import MetricsInputError
from equicast.market import PriceBar
from equicast.metrics import TRADING_DAYS_PER_YEAR, Metric, SharpeRatio

CLOSES: list[float] = [100, 102, 99, 103, 101, 105]


def daily(start: date, closes: list[float]) -> list[PriceBar]:
    return [
        PriceBar(
            day=start + timedelta(days=i),
            open=close,
            high=close,
            low=close,
            close=close,
            volume=1.0,
        )
        for i, close in enumerate(closes)
    ]


def returns_of(closes: list[float]) -> list[float]:
    return [b / a - 1 for a, b in itertools.pairwise(closes)]


def test_it_is_a_metric() -> None:
    assert isinstance(SharpeRatio(), Metric)


def test_the_defaults_are_one_year_and_no_risk_free_rate() -> None:
    metric = SharpeRatio()

    assert (metric.years, metric.risk_free_rate) == (1, 0.0)


def test_it_is_the_annualised_mean_return_over_its_deviation() -> None:
    returns = returns_of(CLOSES)
    expected = statistics.mean(returns) / statistics.stdev(returns) * math.sqrt(252)

    result = SharpeRatio().calculate(daily(date(2026, 1, 1), CLOSES))

    assert TRADING_DAYS_PER_YEAR == 252
    assert result == pytest.approx(expected)


def test_a_risk_free_rate_lowers_the_ratio() -> None:
    bars = daily(date(2026, 1, 1), CLOSES)
    returns = returns_of(CLOSES)
    expected = (
        (statistics.mean(returns) - 0.05 / TRADING_DAYS_PER_YEAR)
        / statistics.stdev(returns)
        * math.sqrt(TRADING_DAYS_PER_YEAR)
    )

    result = SharpeRatio(risk_free_rate=0.05).calculate(bars)

    assert result == pytest.approx(expected)
    assert result < SharpeRatio().calculate(bars)  # type: ignore[operator]


def test_a_falling_history_is_negative() -> None:
    result = SharpeRatio().calculate(daily(date(2026, 1, 1), [100, 98, 99, 95, 96, 90]))

    assert result is not None
    assert result < 0


def test_no_variation_gives_none() -> None:
    assert SharpeRatio().calculate(daily(date(2026, 1, 1), [100, 100, 100, 100])) is None


def test_no_bars_gives_none() -> None:
    assert SharpeRatio().calculate([]) is None


def test_one_bar_gives_none() -> None:
    assert SharpeRatio().calculate(daily(date(2026, 1, 1), [100])) is None


def test_two_bars_give_one_return_so_none() -> None:
    assert SharpeRatio().calculate(daily(date(2026, 1, 1), [100, 110])) is None


def test_three_bars_are_enough() -> None:
    assert SharpeRatio().calculate(daily(date(2026, 1, 1), [100, 110, 99])) is not None


def test_only_the_trailing_years_count() -> None:
    old = [PriceBar(date(2020, 1, 1), 1, 1, 1, 1, 1.0), PriceBar(date(2020, 1, 2), 9, 9, 9, 9, 1.0)]
    recent = daily(date(2026, 1, 1), CLOSES)

    assert SharpeRatio().calculate([*old, *recent]) == pytest.approx(
        SharpeRatio().calculate(recent)
    )


def test_a_longer_window_includes_older_bars() -> None:
    bars = [*daily(date(2024, 6, 1), [100, 150, 80]), *daily(date(2026, 1, 1), CLOSES)]

    assert SharpeRatio(1).calculate(bars) != SharpeRatio(3).calculate(bars)


@pytest.mark.parametrize("years", [0, -1])
def test_years_below_one_are_rejected(years: int) -> None:
    with pytest.raises(MetricsInputError):
        SharpeRatio(years)


def test_it_is_immutable() -> None:
    metric = SharpeRatio()

    with pytest.raises(AttributeError):
        metric.risk_free_rate = 0.1  # type: ignore[misc]
