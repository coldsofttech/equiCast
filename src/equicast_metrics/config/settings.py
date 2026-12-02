"""The figures' shared settings, read from figures.metrics.toml."""

import tomllib
from pathlib import Path

_CONFIG = tomllib.loads((Path(__file__).parent / "figures.metrics.toml").read_text(encoding="utf-8"))
CAGR_YEARS: tuple[int, ...] = tuple(_CONFIG["growth"]["cagr_years"])
PRESSURE_YEARS: int = _CONFIG["pressure"]["years"]
TRADING_DAYS_PER_YEAR: int = _CONFIG["risk"]["trading_days_per_year"]
