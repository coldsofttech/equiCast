"""Every figure run through the public API on realistic price histories."""

import logging
import subprocess
import sys
from datetime import date, timedelta

import pytest

import equicast.metrics
from equicast.errors import MetricsError, MetricsInputError
from equicast.market import PriceBar
from equicast.metrics import (
    CAGR,
    CAGR_YEARS,
    AnnualizedVolatility,
    BuySellPressure,
    DividendFrequency,
    MaxDrawdown,
    Metric,
    SharpeRatio,
    TrailingRange,
)

START = date(2021, 1, 1)
DAYS = 365 * 6


def history(closes: list[float], volume: float = 1_000.0, start: date = START) -> list[PriceBar]:
    """One bar a day, each with a range of 1% either side of its close, closing at the middle."""
    return [
        PriceBar(
            day=start + timedelta(days=i),
            open=close,
            high=close * 1.01,
            low=close * 0.99,
            close=close,
            volume=volume,
        )
        for i, close in enumerate(closes)
    ]


def steady_growth(rate: float = 0.10, days: int = DAYS) -> list[PriceBar]:
    return history([100 * (1 + rate) ** (i / 365) for i in range(days)])


def swinging(days: int = 400) -> list[PriceBar]:
    """A price that rises and falls on a fixed pattern, so every figure has something to say."""
    pattern = [0.0, 1.5, -1.0, 2.0, -2.5, 1.0, 0.5, -1.5]
    closes = [100.0]
    for i in range(1, days):
        closes.append(closes[-1] * (1 + pattern[i % len(pattern)] / 100))
    # Closing at different points of the day's range, so there is buying and selling to see.
    return [
        PriceBar(
            day=bar.day,
            open=bar.open,
            high=bar.close * (1 + 0.01 * (1 + i % 3)),
            low=bar.close * 0.99,
            close=bar.close,
            volume=bar.volume,
        )
        for i, bar in enumerate(history(closes))
    ]


def test_steady_growth_is_measured_the_same_over_every_period() -> None:
    bars = steady_growth(0.10)

    for years in (year for year in CAGR_YEARS if year <= 5):
        assert CAGR(years).calculate(bars) == pytest.approx(0.10, abs=0.002)
    assert CAGR(10).calculate(bars) is None


def test_steady_growth_has_no_drawdown_and_almost_no_volatility() -> None:
    bars = steady_growth(0.10)

    assert MaxDrawdown().calculate(bars) == 0.0
    assert AnnualizedVolatility().calculate(bars) == pytest.approx(0.0, abs=1e-6)


def test_the_range_of_a_steadily_growing_price_runs_from_a_year_ago_to_now() -> None:
    bars = steady_growth(0.10)

    low, high = TrailingRange(1).calculate(bars) or (0, 0)

    assert low == pytest.approx(bars[-365].close * 0.99)
    assert high == pytest.approx(bars[-1].close * 1.01)


def test_a_crash_and_recovery_is_seen_as_a_drawdown() -> None:
    closes = [100.0] * 100 + [50.0] * 100 + [100.0] * 100
    bars = history(closes, start=date(2026, 1, 1))

    assert MaxDrawdown().calculate(bars) == pytest.approx(-0.50)


def test_a_swinging_price_gives_every_figure_a_value() -> None:
    bars = swinging()

    assert CAGR(1).calculate(bars) is not None
    assert AnnualizedVolatility().calculate(bars) > 0  # type: ignore[operator]
    assert SharpeRatio().calculate(bars) is not None
    assert MaxDrawdown().calculate(bars) < 0  # type: ignore[operator]
    assert TrailingRange().calculate(bars) is not None
    assert BuySellPressure().calculate(bars) is not None


def test_closing_in_the_middle_of_every_range_has_no_pressure() -> None:
    assert BuySellPressure().calculate(steady_growth()) is None


def test_a_price_closing_near_its_high_leans_towards_buyers() -> None:
    bars = [
        PriceBar(bar.day, bar.open, bar.high, bar.low, bar.high * 0.999, bar.volume)
        for bar in steady_growth(days=400)
    ]

    buyers, sellers = BuySellPressure().calculate(bars) or (0.0, 0.0)

    assert buyers > sellers
    assert buyers + sellers == pytest.approx(1.0)


def test_periods_longer_than_the_history_give_none_and_shorter_ones_do_not() -> None:
    bars = steady_growth(days=365 * 2 + 30)

    results = {years: CAGR(years).calculate(bars) for years in CAGR_YEARS}

    assert results[1] is not None
    assert results[2] is not None
    assert results[3] is None
    assert results[5] is None
    assert results[10] is None


def test_the_figures_do_not_change_the_history_they_are_given() -> None:
    bars = swinging()
    before = list(bars)

    for metric in (
        CAGR(1),
        AnnualizedVolatility(),
        BuySellPressure(),
        MaxDrawdown(),
        SharpeRatio(),
        TrailingRange(),
    ):
        metric.calculate(bars)

    assert bars == before


def test_one_figure_can_be_used_on_many_histories() -> None:
    volatility = AnnualizedVolatility()

    calm = volatility.calculate(history([100 + (i % 2) for i in range(300)]))
    wild = volatility.calculate(history([100 + (i % 2) * 30 for i in range(300)]))

    assert calm is not None
    assert wild is not None
    assert wild > calm


def test_every_figure_is_a_metric() -> None:
    metrics = [
        CAGR(1),
        AnnualizedVolatility(),
        BuySellPressure(),
        DividendFrequency(),
        MaxDrawdown(),
        SharpeRatio(),
        TrailingRange(),
    ]

    assert all(isinstance(metric, Metric) for metric in metrics)


@pytest.mark.parametrize(
    ("payments", "name"),
    [(0, None), (1, "Annual"), (2, "Semi-annual"), (4, "Quarterly"), (12, "Monthly")],
)
def test_dividend_frequency_names_a_years_payments(payments: int, name: str | None) -> None:
    assert DividendFrequency().calculate(payments) == name


@pytest.mark.parametrize(
    "build",
    [CAGR, AnnualizedVolatility, BuySellPressure, MaxDrawdown, SharpeRatio, TrailingRange],
)
def test_a_bad_period_is_caught_as_a_metrics_error_or_a_value_error(build) -> None:  # type: ignore[no-untyped-def]
    with pytest.raises(MetricsError):
        build(0)
    with pytest.raises(ValueError, match="at least 1"):
        build(-3)


def test_a_bad_payment_count_is_a_metrics_input_error() -> None:
    with pytest.raises(MetricsInputError):
        DividendFrequency().calculate(-1)


def test_a_start_price_that_is_not_positive_is_logged_and_not_printed(
    caplog: pytest.LogCaptureFixture, capsys: pytest.CaptureFixture[str]
) -> None:
    bars = history([0.0] + [100.0] * 365)

    with caplog.at_level(logging.WARNING, logger="equicast.metrics"):
        assert CAGR(1).calculate(bars) is None

    assert "non-positive start price" in caplog.text
    assert capsys.readouterr().out == ""


def test_the_logger_has_a_null_handler_so_the_application_decides() -> None:
    handlers = logging.getLogger("equicast.metrics").handlers

    assert any(isinstance(handler, logging.NullHandler) for handler in handlers)


def test_every_name_in_all_can_be_imported() -> None:
    for name in equicast.metrics.__all__:
        assert getattr(equicast.metrics, name) is not None


def test_an_unknown_name_is_an_attribute_error() -> None:
    with pytest.raises(AttributeError, match="no attribute"):
        _ = equicast.metrics.Nonexistent


def test_dir_lists_the_public_names() -> None:
    assert set(equicast.metrics.__all__) <= set(dir(equicast.metrics))


def run(code: str) -> str:
    return subprocess.run(
        [sys.executable, "-I", "-c", code], capture_output=True, text=True, check=True
    ).stdout


def test_importing_the_package_does_not_load_the_market_package_or_the_figures() -> None:
    out = run(
        "import sys, equicast.metrics\n"
        "print('equicast.market' in sys.modules, 'equicast.metrics._cagr' in sys.modules)"
    )

    assert out.split() == ["False", "False"]


def test_a_figure_is_loaded_when_it_is_first_used() -> None:
    out = run(
        "import sys, equicast.metrics\n"
        "equicast.metrics.CAGR\n"
        "print('equicast.metrics._cagr' in sys.modules,"
        " 'equicast.metrics._sharpe_ratio' in sys.modules)"
    )

    assert out.split() == ["True", "False"]
