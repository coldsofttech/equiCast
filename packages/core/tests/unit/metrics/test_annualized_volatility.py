import itertools
import math
import statistics
from datetime import date, timedelta

import pytest

from equicast.errors._metrics import MetricsInputError
from equicast.market import PriceBar
from equicast.metrics import TRADING_DAYS_PER_YEAR, AnnualizedVolatility, Metric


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


def test_it_is_a_metric() -> None:
    assert isinstance(AnnualizedVolatility(), Metric)


def test_years_default_to_one() -> None:
    assert AnnualizedVolatility().years == 1


def test_it_is_the_annualised_standard_deviation_of_daily_returns() -> None:
    closes: list[float] = [100, 102, 99, 103, 101]
    returns = [b / a - 1 for a, b in itertools.pairwise(closes)]
    expected = statistics.stdev(returns) * math.sqrt(TRADING_DAYS_PER_YEAR)

    result = AnnualizedVolatility().calculate(daily(date(2026, 1, 1), closes))

    assert result == pytest.approx(expected)


def test_a_steady_climb_in_equal_steps_has_little_volatility() -> None:
    closes = [100.0 * 1.01**i for i in range(30)]

    result = AnnualizedVolatility().calculate(daily(date(2026, 1, 1), closes))

    assert result == pytest.approx(0.0, abs=1e-9)


def test_a_more_jumpy_history_has_more_volatility() -> None:
    calm = daily(date(2026, 1, 1), [100, 101, 100, 101, 100])
    jumpy = daily(date(2026, 1, 1), [100, 120, 90, 125, 85])

    assert AnnualizedVolatility().calculate(jumpy) > AnnualizedVolatility().calculate(calm)  # type: ignore[operator]


def test_no_bars_gives_none() -> None:
    assert AnnualizedVolatility().calculate([]) is None


def test_one_bar_gives_none() -> None:
    assert AnnualizedVolatility().calculate(daily(date(2026, 1, 1), [100])) is None


def test_two_bars_give_one_return_so_none() -> None:
    assert AnnualizedVolatility().calculate(daily(date(2026, 1, 1), [100, 110])) is None


def test_three_bars_are_enough() -> None:
    assert AnnualizedVolatility().calculate(daily(date(2026, 1, 1), [100, 110, 99])) is not None


def test_only_the_trailing_years_count() -> None:
    old = [PriceBar(date(2020, 1, 1), 1, 1, 1, 1, 1.0), PriceBar(date(2020, 1, 2), 9, 9, 9, 9, 1.0)]
    recent = daily(date(2026, 1, 1), [100, 102, 99, 103])

    with_old = AnnualizedVolatility().calculate([*old, *recent])
    without_old = AnnualizedVolatility().calculate(recent)

    assert with_old == pytest.approx(without_old)


def test_a_longer_window_includes_older_bars() -> None:
    bars = [
        *daily(date(2024, 6, 1), [100, 150, 80]),
        *daily(date(2026, 1, 1), [100, 102, 99, 103]),
    ]

    one_year = AnnualizedVolatility(1).calculate(bars)
    three_years = AnnualizedVolatility(3).calculate(bars)

    assert one_year != three_years


def test_a_zero_close_is_skipped() -> None:
    result = AnnualizedVolatility().calculate(daily(date(2026, 1, 1), [0, 10, 11, 10]))

    assert result is not None


@pytest.mark.parametrize("years", [0, -1])
def test_years_below_one_are_rejected(years: int) -> None:
    with pytest.raises(MetricsInputError):
        AnnualizedVolatility(years)


def test_it_is_immutable() -> None:
    metric = AnnualizedVolatility()

    with pytest.raises(AttributeError):
        metric.years = 2  # type: ignore[misc]
