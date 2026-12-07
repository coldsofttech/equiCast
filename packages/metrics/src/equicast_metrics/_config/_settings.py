"""The figures' shared settings, read from figures.metrics.toml."""

import tomllib
from pathlib import Path

_FILE = Path(__file__).parent / "figures.metrics.toml"
_CONFIG = tomllib.loads(_FILE.read_text(encoding="utf-8"))
CAGR_YEARS: tuple[int, ...] = tuple(_CONFIG["growth"]["cagr_years"])
PRESSURE_YEARS: int = _CONFIG["pressure"]["years"]
TRADING_DAYS_PER_YEAR: int = _CONFIG["risk"]["trading_days_per_year"]
_DEFAULT_YEARS: int = _CONFIG["defaults"]["years"]
_MIN_VOLUME_SHARE: float = _CONFIG["pressure"]["min_volume_share"]
_MONTHLY_PAYMENTS: int = _CONFIG["dividend"]["monthly_payments"]
_QUARTERLY_PAYMENTS: int = _CONFIG["dividend"]["quarterly_payments"]
