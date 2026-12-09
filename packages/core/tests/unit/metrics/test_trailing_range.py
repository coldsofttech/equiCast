from datetime import date

import pytest

from equicast.errors._metrics import MetricsInputError
from equicast.market import PriceBar
from equicast.metrics import Metric, TrailingRange


def bar(day: date, low: float, high: float) -> PriceBar:
    mid = (low + high) / 2
    return PriceBar(day=day, open=mid, high=high, low=low, close=mid, volume=1.0)


def test_it_is_a_metric() -> None:
    assert isinstance(TrailingRange(), Metric)


def test_years_default_to_one() -> None:
    assert TrailingRange().years == 1


def test_it_is_the_lowest_low_and_highest_high() -> None:
    bars = [
        bar(date(2026, 1, 5), 90, 110),
        bar(date(2026, 3, 5), 80, 100),
        bar(date(2026, 5, 5), 95, 130),
    ]

    assert TrailingRange().calculate(bars) == (80, 130)


def test_one_bar_is_its_own_range() -> None:
    assert TrailingRange().calculate([bar(date(2026, 1, 5), 90, 110)]) == (90, 110)


def test_the_low_and_the_high_can_come_from_different_days() -> None:
    bars = [bar(date(2026, 1, 5), 50, 60), bar(date(2026, 2, 5), 100, 200)]

    assert TrailingRange().calculate(bars) == (50, 200)


def test_a_flat_price_has_equal_low_and_high() -> None:
    assert TrailingRange().calculate([bar(date(2026, 1, 5), 100, 100)]) == (100, 100)


def test_no_bars_gives_none() -> None:
    assert TrailingRange().calculate([]) is None


def test_only_the_trailing_years_count() -> None:
    bars = [
        bar(date(2024, 1, 5), 1, 999),
        bar(date(2025, 6, 15), 1, 999),  # on the cutoff day, so out
        bar(date(2025, 6, 16), 90, 110),
        bar(date(2026, 6, 15), 95, 120),
    ]

    assert TrailingRange(1).calculate(bars) == (90, 120)


def test_a_longer_window_includes_older_bars() -> None:
    bars = [bar(date(2024, 6, 20), 40, 300), bar(date(2026, 6, 15), 95, 120)]

    assert TrailingRange(3).calculate(bars) == (40, 300)


def test_a_history_shorter_than_the_window_uses_all_of_it() -> None:
    bars = [bar(date(2026, 1, 5), 90, 110), bar(date(2026, 2, 5), 80, 100)]

    assert TrailingRange(5).calculate(bars) == (80, 110)


def test_the_result_is_a_low_high_pair() -> None:
    low, high = TrailingRange().calculate([bar(date(2026, 1, 5), 90, 110)]) or (0, 0)

    assert low <= high


@pytest.mark.parametrize("years", [0, -1])
def test_years_below_one_are_rejected(years: int) -> None:
    with pytest.raises(MetricsInputError):
        TrailingRange(years)


def test_it_is_immutable() -> None:
    metric = TrailingRange()

    with pytest.raises(AttributeError):
        metric.years = 2  # type: ignore[misc]
