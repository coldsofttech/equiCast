from datetime import date, timedelta

import pytest

from equicast.errors._metrics import MetricsInputError
from equicast.market import PriceBar
from equicast.metrics._helpers._windows import (
    _daily_returns,
    _require_years,
    _trailing_bars,
    _years_before,
)


def bar(day: date, close: float = 100.0) -> PriceBar:
    return PriceBar(day=day, open=close, high=close, low=close, close=close, volume=1.0)


def daily(start: date, closes: list[float]) -> list[PriceBar]:
    return [bar(start + timedelta(days=i), close) for i, close in enumerate(closes)]


def test_years_before_goes_back_whole_years() -> None:
    assert _years_before(date(2026, 6, 15), 3) == date(2023, 6, 15)


def test_years_before_moves_29_february_to_the_28th() -> None:
    assert _years_before(date(2024, 2, 29), 1) == date(2023, 2, 28)


def test_years_before_keeps_29_february_in_a_leap_year() -> None:
    assert _years_before(date(2024, 2, 29), 4) == date(2020, 2, 29)


def test_trailing_bars_of_nothing_is_empty() -> None:
    assert _trailing_bars([], 1) == []


def test_trailing_bars_drops_the_bar_on_the_cutoff_day() -> None:
    bars = [bar(date(2025, 6, 15)), bar(date(2025, 6, 16)), bar(date(2026, 6, 15))]

    assert [b.day for b in _trailing_bars(bars, 1)] == [date(2025, 6, 16), date(2026, 6, 15)]


def test_trailing_bars_keeps_everything_in_a_short_history() -> None:
    bars = daily(date(2026, 1, 1), [1, 2, 3])

    assert _trailing_bars(bars, 5) == bars


def test_daily_returns_are_the_change_between_closes() -> None:
    bars = daily(date(2026, 1, 1), [100, 110, 99])

    assert _daily_returns(bars, 1) == pytest.approx([0.1, -0.1])


def test_daily_returns_of_nothing_is_empty() -> None:
    assert _daily_returns([], 1) == []


def test_daily_returns_of_one_bar_is_empty() -> None:
    assert _daily_returns(daily(date(2026, 1, 1), [100]), 1) == []


def test_daily_returns_skip_a_change_from_a_zero_close() -> None:
    bars = daily(date(2026, 1, 1), [0, 10, 20])

    assert _daily_returns(bars, 1) == pytest.approx([1.0])


def test_daily_returns_only_cover_the_trailing_years() -> None:
    bars = [bar(date(2024, 1, 1), 50), bar(date(2026, 1, 1), 100), bar(date(2026, 1, 2), 110)]

    assert _daily_returns(bars, 1) == pytest.approx([0.1])


@pytest.mark.parametrize("years", [1, 2, 10])
def test_require_years_accepts_one_or_more(years: int) -> None:
    _require_years(years)


@pytest.mark.parametrize("years", [0, -1])
def test_require_years_rejects_less_than_one(years: int) -> None:
    with pytest.raises(MetricsInputError, match=f"got {years}"):
        _require_years(years)


def test_require_years_error_is_a_value_error() -> None:
    with pytest.raises(ValueError, match="at least 1"):
        _require_years(0)
