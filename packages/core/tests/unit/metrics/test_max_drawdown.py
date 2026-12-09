from datetime import date, timedelta

import pytest

from equicast.errors._metrics import MetricsInputError
from equicast.market import PriceBar
from equicast.metrics import MaxDrawdown, Metric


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
    assert isinstance(MaxDrawdown(), Metric)


def test_years_default_to_one() -> None:
    assert MaxDrawdown().years == 1


def test_it_is_the_largest_fall_from_a_peak() -> None:
    bars = daily(date(2026, 1, 1), [100, 120, 90, 110])

    assert MaxDrawdown().calculate(bars) == pytest.approx(-0.25)


def test_the_largest_of_several_falls_is_used() -> None:
    bars = daily(date(2026, 1, 1), [100, 90, 120, 60, 130, 117])

    assert MaxDrawdown().calculate(bars) == pytest.approx(-0.50)


def test_the_fall_is_measured_from_the_highest_peak_so_far() -> None:
    bars = daily(date(2026, 1, 1), [100, 150, 120, 100])

    assert MaxDrawdown().calculate(bars) == pytest.approx(100 / 150 - 1)


def test_a_fall_before_the_peak_does_not_count_as_from_it() -> None:
    bars = daily(date(2026, 1, 1), [100, 80, 200])

    assert MaxDrawdown().calculate(bars) == pytest.approx(-0.20)


def test_a_history_that_only_rises_has_no_drawdown() -> None:
    bars = daily(date(2026, 1, 1), [100, 110, 120])

    assert MaxDrawdown().calculate(bars) == 0.0


def test_a_flat_history_has_no_drawdown() -> None:
    assert MaxDrawdown().calculate(daily(date(2026, 1, 1), [100, 100, 100])) == 0.0


def test_one_bar_has_no_drawdown() -> None:
    assert MaxDrawdown().calculate(daily(date(2026, 1, 1), [100])) == 0.0


def test_the_result_is_never_positive() -> None:
    bars = daily(date(2026, 1, 1), [100, 130, 70, 160, 150])

    assert MaxDrawdown().calculate(bars) <= 0  # type: ignore[operator]


def test_no_bars_gives_none() -> None:
    assert MaxDrawdown().calculate([]) is None


def test_a_zero_close_is_skipped_until_there_is_a_peak() -> None:
    bars = daily(date(2026, 1, 1), [0, 0, 100, 80])

    assert MaxDrawdown().calculate(bars) == pytest.approx(-0.20)


def test_only_the_trailing_years_count() -> None:
    old = [PriceBar(date(2024, 1, 1), 500, 500, 500, 500, 1.0)]
    recent = daily(date(2026, 1, 1), [100, 90, 95])

    assert MaxDrawdown(1).calculate([*old, *recent]) == pytest.approx(-0.10)


def test_a_longer_window_includes_older_peaks() -> None:
    old = [PriceBar(date(2024, 6, 20), 500, 500, 500, 500, 1.0)]
    recent = daily(date(2026, 1, 1), [100, 90, 95])

    assert MaxDrawdown(3).calculate([*old, *recent]) == pytest.approx(-0.82)


@pytest.mark.parametrize("years", [0, -1])
def test_years_below_one_are_rejected(years: int) -> None:
    with pytest.raises(MetricsInputError):
        MaxDrawdown(years)


def test_it_is_immutable() -> None:
    metric = MaxDrawdown()

    with pytest.raises(AttributeError):
        metric.years = 2  # type: ignore[misc]
