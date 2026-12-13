import logging
from datetime import date

import pytest

from equicast.errors._metrics import MetricsInputError
from equicast.market import PriceBar
from equicast.metrics import CAGR, Metric


def bar(day: date, close: float) -> PriceBar:
    return PriceBar(day=day, open=close, high=close, low=close, close=close, volume=1.0)


def test_it_is_a_metric() -> None:
    assert isinstance(CAGR(1), Metric)


def test_years_are_required() -> None:
    with pytest.raises(TypeError):
        CAGR()  # type: ignore[call-arg]


def test_it_is_the_compound_growth_per_year() -> None:
    bars = [bar(date(2024, 6, 15), 100), bar(date(2026, 6, 15), 121)]

    assert CAGR(2).calculate(bars) == pytest.approx(0.10)


def test_one_year_is_the_plain_change() -> None:
    bars = [bar(date(2025, 6, 15), 200), bar(date(2026, 6, 15), 250)]

    assert CAGR(1).calculate(bars) == pytest.approx(0.25)


def test_a_fall_is_negative() -> None:
    bars = [bar(date(2025, 6, 15), 100), bar(date(2026, 6, 15), 80)]

    assert CAGR(1).calculate(bars) == pytest.approx(-0.20)


def test_no_change_is_zero() -> None:
    bars = [bar(date(2025, 6, 15), 100), bar(date(2026, 6, 15), 100)]

    assert CAGR(1).calculate(bars) == pytest.approx(0.0)


def test_the_start_is_the_last_close_on_or_before_the_cutoff() -> None:
    bars = [
        bar(date(2025, 6, 10), 50),
        bar(date(2025, 6, 13), 100),  # the last close before the cutoff, which is a weekend
        bar(date(2025, 6, 16), 500),
        bar(date(2026, 6, 14), 200),
    ]

    assert CAGR(1).calculate(bars) == pytest.approx(1.0)


def test_a_bar_on_the_cutoff_day_is_the_start() -> None:
    bars = [
        bar(date(2025, 6, 14), 50),
        bar(date(2025, 6, 15), 100),
        bar(date(2026, 6, 15), 150),
    ]

    assert CAGR(1).calculate(bars) == pytest.approx(0.5)


def test_a_leap_day_counts_back_to_the_28th() -> None:
    bars = [bar(date(2023, 2, 28), 100), bar(date(2024, 2, 29), 110)]

    assert CAGR(1).calculate(bars) == pytest.approx(0.10)


def test_a_history_that_does_not_reach_back_gives_none() -> None:
    bars = [bar(date(2025, 6, 16), 100), bar(date(2026, 6, 15), 150)]

    assert CAGR(1).calculate(bars) is None


def test_no_bars_gives_none() -> None:
    assert CAGR(1).calculate([]) is None


def test_one_bar_gives_none() -> None:
    assert CAGR(1).calculate([bar(date(2026, 6, 15), 100)]) is None


@pytest.mark.parametrize("start", [0, -5])
def test_a_start_price_that_is_not_positive_gives_none(
    start: float, caplog: pytest.LogCaptureFixture
) -> None:
    bars = [bar(date(2025, 6, 15), start), bar(date(2026, 6, 15), 100)]

    with caplog.at_level(logging.WARNING, logger="equicast.metrics"):
        result = CAGR(1).calculate(bars)

    assert result is None
    assert "non-positive start price" in caplog.text


def test_a_good_start_price_logs_nothing(caplog: pytest.LogCaptureFixture) -> None:
    bars = [bar(date(2025, 6, 15), 100), bar(date(2026, 6, 15), 110)]

    with caplog.at_level(logging.WARNING, logger="equicast.metrics"):
        CAGR(1).calculate(bars)

    assert caplog.text == ""


def test_one_instance_works_on_many_histories() -> None:
    cagr = CAGR(1)
    up = [bar(date(2025, 6, 15), 100), bar(date(2026, 6, 15), 110)]
    down = [bar(date(2025, 6, 15), 100), bar(date(2026, 6, 15), 90)]

    assert cagr.calculate(up) == pytest.approx(0.10)
    assert cagr.calculate(down) == pytest.approx(-0.10)


@pytest.mark.parametrize("years", [0, -1])
def test_years_below_one_are_rejected(years: int) -> None:
    with pytest.raises(MetricsInputError):
        CAGR(years)


def test_it_is_immutable() -> None:
    cagr = CAGR(1)

    with pytest.raises(AttributeError):
        cagr.years = 2  # type: ignore[misc]
