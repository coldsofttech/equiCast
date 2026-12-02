"""The shipped figures.metrics.toml, read through the package's public API."""

import equicast_metrics
from equicast_metrics import BuySellPressure


def test_the_shipped_settings_are_sensible() -> None:
    years = equicast_metrics.CAGR_YEARS

    assert years == tuple(sorted(set(years)))
    assert all(year >= 1 for year in years)
    assert equicast_metrics.PRESSURE_YEARS >= 1
    assert equicast_metrics.TRADING_DAYS_PER_YEAR > 0


def test_buy_sell_pressure_defaults_to_the_configured_years() -> None:
    assert BuySellPressure().years == equicast_metrics.PRESSURE_YEARS
