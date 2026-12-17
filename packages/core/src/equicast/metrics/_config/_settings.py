"""The figures' shared settings, read from metrics.toml."""

from __future__ import annotations

import tomllib
from pathlib import Path

_FILE = Path(__file__).with_name("metrics.toml")
_TOML = tomllib.loads(_FILE.read_text(encoding="utf-8"))
_CAGR = _TOML["growth"]
_PRESSURE = _TOML["pressure"]
_DIVIDEND = _TOML["dividend"]
CAGR_YEARS: tuple[int, ...] = tuple(_CAGR["cagr_years"])
PRESSURE_YEARS: int = _PRESSURE["years"]
TRADING_DAYS_PER_YEAR: int = _TOML["risk"]["trading_days_per_year"]
_DEFAULT_YEARS: int = _TOML["defaults"]["years"]
_MIN_VOLUME_SHARE: float = _PRESSURE["min_volume_share"]
_MONTHLY_PAYMENTS: int = _DIVIDEND["monthly_payments"]
_QUARTERLY_PAYMENTS: int = _DIVIDEND["quarterly_payments"]
