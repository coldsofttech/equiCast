from datetime import date, timedelta

import pytest
from equicast_market import PriceBar

from equicast_metrics.errors import MetricsInputError
from equicast_metrics.helpers.windows import (
    daily_returns,
    require_years,
    trailing_bars,
    years_before,
)


def bar(day: date, close: float = 100.0) -> PriceBar:
    return PriceBar(day=day, open=close, high=close, low=close, close=close, volume=1.0)


def daily(start: date, closes: list[float]) -> list[PriceBar]:
    return [bar(start + timedelta(days=i), close) for i, close in enumerate(closes)]


def test_years_before_goes_back_whole_years() -> None:
    assert years_before(date(2026, 6, 15), 3) == date(2023, 6, 15)


def test_years_before_moves_29_february_to_the_28th() -> None:
    assert years_before(date(2024, 2, 29), 1) == date(2023, 2, 28)


def test_years_before_keeps_29_february_in_a_leap_year() -> None:
    assert years_before(date(2024, 2, 29), 4) == date(2020, 2, 29)


def test_trailing_bars_of_nothing_is_empty() -> None:
    assert trailing_bars([], 1) == []


def test_trailing_bars_drops_the_bar_on_the_cutoff_day() -> None:
    bars = [bar(date(2025, 6, 15)), bar(date(2025, 6, 16)), bar(date(2026, 6, 15))]

    assert [b.day for b in trailing_bars(bars, 1)] == [date(2025, 6, 16), date(2026, 6, 15)]


def test_trailing_bars_keeps_everything_in_a_short_history() -> None:
    bars = daily(date(2026, 1, 1), [1, 2, 3])

    assert trailing_bars(bars, 5) == bars


def test_daily_returns_are_the_change_between_closes() -> None:
    bars = daily(date(2026, 1, 1), [100, 110, 99])

    assert daily_returns(bars, 1) == pytest.approx([0.1, -0.1])


def test_daily_returns_of_nothing_is_empty() -> None:
    assert daily_returns([], 1) == []


def test_daily_returns_of_one_bar_is_empty() -> None:
    assert daily_returns(daily(date(2026, 1, 1), [100]), 1) == []


def test_daily_returns_skip_a_change_from_a_zero_close() -> None:
    bars = daily(date(2026, 1, 1), [0, 10, 20])

    assert daily_returns(bars, 1) == pytest.approx([1.0])


def test_daily_returns_only_cover_the_trailing_years() -> None:
    bars = [bar(date(2024, 1, 1), 50), bar(date(2026, 1, 1), 100), bar(date(2026, 1, 2), 110)]

    assert daily_returns(bars, 1) == pytest.approx([0.1])


@pytest.mark.parametrize("years", [1, 2, 10])
def test_require_years_accepts_one_or_more(years: int) -> None:
    require_years(years)


@pytest.mark.parametrize("years", [0, -1])
def test_require_years_rejects_less_than_one(years: int) -> None:
    with pytest.raises(MetricsInputError, match=f"got {years}"):
        require_years(years)


def test_require_years_error_is_a_value_error() -> None:
    with pytest.raises(ValueError, match="at least 1"):
        require_years(0)
