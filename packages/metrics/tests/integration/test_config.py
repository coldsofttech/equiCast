"""The shipped figures.metrics.toml, read through the package's public API."""

import pytest

import equicast_metrics
from equicast_metrics import (
    AnnualizedVolatility,
    BuySellPressure,
    MaxDrawdown,
    SharpeRatio,
    TrailingRange,
)
from equicast_metrics._config import _settings


def test_the_shipped_settings_are_sensible() -> None:
    years = equicast_metrics.CAGR_YEARS

    assert years == tuple(sorted(set(years)))
    assert all(year >= 1 for year in years)
    assert equicast_metrics.PRESSURE_YEARS >= 1
    assert equicast_metrics.TRADING_DAYS_PER_YEAR > 0


def test_buy_sell_pressure_defaults_to_the_configured_years() -> None:
    assert BuySellPressure().years == equicast_metrics.PRESSURE_YEARS


def test_the_shipped_thresholds_are_sensible() -> None:
    assert _settings._DEFAULT_YEARS >= 1
    assert 0 < _settings._MIN_VOLUME_SHARE <= 1
    assert 2 < _settings._QUARTERLY_PAYMENTS < _settings._MONTHLY_PAYMENTS <= 12


@pytest.mark.parametrize("metric", [AnnualizedVolatility, SharpeRatio, MaxDrawdown, TrailingRange])
def test_the_period_defaults_to_the_configured_years(
    metric: type[AnnualizedVolatility | SharpeRatio | MaxDrawdown | TrailingRange],
) -> None:
    assert metric().years == _settings._DEFAULT_YEARS
