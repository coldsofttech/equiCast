"""The figures' shared settings, read from figures.core.toml."""

from __future__ import annotations

from equicast._config import _catalog as catalog

_CAGR = catalog._section("growth", catalog._FIGURES)
_PRESSURE = catalog._section("pressure", catalog._FIGURES)
_DIVIDEND = catalog._section("dividend", catalog._FIGURES)
CAGR_YEARS: tuple[int, ...] = tuple(_CAGR["cagr_years"])
PRESSURE_YEARS: int = _PRESSURE["years"]
TRADING_DAYS_PER_YEAR: int = catalog._section("risk", catalog._FIGURES)["trading_days_per_year"]
_DEFAULT_YEARS: int = catalog._section("defaults", catalog._FIGURES)["years"]
_MIN_VOLUME_SHARE: float = _PRESSURE["min_volume_share"]
_MONTHLY_PAYMENTS: int = _DIVIDEND["monthly_payments"]
_QUARTERLY_PAYMENTS: int = _DIVIDEND["quarterly_payments"]
