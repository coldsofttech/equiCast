from datetime import date

import pytest

from equicast.errors._metrics import MetricsInputError
from equicast.market import PriceBar
from equicast.metrics import PRESSURE_YEARS, BuySellPressure, Metric

DAY = date(2026, 6, 15)


def bar(low: float, high: float, close: float, volume: float, day: date = DAY) -> PriceBar:
    return PriceBar(day=day, open=close, high=high, low=low, close=close, volume=volume)


def at_high(volume: float, day: date = DAY) -> PriceBar:
    return bar(10, 20, 20, volume, day)


def at_low(volume: float, day: date = DAY) -> PriceBar:
    return bar(10, 20, 10, volume, day)


def test_it_is_a_metric() -> None:
    assert isinstance(BuySellPressure(), Metric)


def test_years_default_to_the_configured_years() -> None:
    assert BuySellPressure().years == PRESSURE_YEARS


def test_closing_at_the_high_is_all_buying() -> None:
    assert BuySellPressure().calculate([at_high(100)]) == pytest.approx((1.0, 0.0))


def test_closing_at_the_low_is_all_selling() -> None:
    assert BuySellPressure().calculate([at_low(100)]) == pytest.approx((0.0, 1.0))


def test_buying_and_selling_are_shares_of_the_volume_flow() -> None:
    bars = [at_high(300, date(2026, 6, 12)), at_low(100, date(2026, 6, 15))]

    assert BuySellPressure().calculate(bars) == pytest.approx((0.75, 0.25))


def test_a_close_part_way_up_the_range_counts_part_of_the_volume() -> None:
    # Closing three quarters of the way up the range is +0.5 of the volume.
    bars = [bar(10, 20, 17.5, 100, date(2026, 6, 12)), at_low(50, date(2026, 6, 15))]

    assert BuySellPressure().calculate(bars) == pytest.approx((0.5, 0.5))


def test_the_two_shares_add_up_to_one() -> None:
    bars = [
        bar(10, 20, 14, 120, date(2026, 6, 10)),
        bar(10, 20, 18, 80, date(2026, 6, 11)),
        bar(10, 20, 12, 200, date(2026, 6, 12)),
    ]

    buyers, sellers = BuySellPressure().calculate(bars) or (0.0, 0.0)

    assert buyers + sellers == pytest.approx(1.0)


def test_a_day_with_no_range_adds_nothing() -> None:
    bars = [at_high(100, date(2026, 6, 12)), bar(15, 15, 15, 9999, date(2026, 6, 15))]

    assert BuySellPressure().calculate(bars) == pytest.approx((1.0, 0.0))


def test_only_days_with_no_range_gives_none() -> None:
    assert BuySellPressure().calculate([bar(15, 15, 15, 100)]) is None


def test_closing_mid_range_has_no_flow_so_none() -> None:
    assert BuySellPressure().calculate([bar(10, 20, 15, 100)]) is None


def test_no_bars_gives_none() -> None:
    assert BuySellPressure().calculate([]) is None


def test_fewer_than_half_the_days_with_volume_gives_none() -> None:
    bars = [at_high(100, date(2026, 6, 10)), at_high(0, date(2026, 6, 11)), at_high(0, DAY)]

    assert BuySellPressure().calculate(bars) is None


def test_half_the_days_with_volume_is_enough() -> None:
    bars = [at_high(100, date(2026, 6, 11)), at_high(0, DAY)]

    assert BuySellPressure().calculate(bars) == pytest.approx((1.0, 0.0))


def test_only_the_trailing_years_count() -> None:
    bars = [at_low(1000, date(2024, 1, 2)), at_high(100, date(2026, 1, 2)), at_high(100, DAY)]

    assert BuySellPressure(1).calculate(bars) == pytest.approx((1.0, 0.0))


def test_a_longer_window_includes_older_bars() -> None:
    bars = [at_low(100, date(2024, 6, 20)), at_high(100, date(2026, 1, 2))]

    assert BuySellPressure(3).calculate(bars) == pytest.approx((0.5, 0.5))


@pytest.mark.parametrize("years", [0, -1])
def test_years_below_one_are_rejected(years: int) -> None:
    with pytest.raises(MetricsInputError):
        BuySellPressure(years)


def test_it_is_immutable() -> None:
    metric = BuySellPressure()

    with pytest.raises(AttributeError):
        metric.years = 2  # type: ignore[misc]
