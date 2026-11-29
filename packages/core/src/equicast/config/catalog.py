"""Read the files shipped with the package: ``config/`` (TOML), ``data/`` and ``templates/``."""

import json
import tomllib
from functools import cache
from pathlib import Path
from typing import Any

CONFIG_DIR = Path(__file__).parent
DATA_DIR = CONFIG_DIR.parent / "data"
TEMPLATES_DIR = CONFIG_DIR.parent / "templates"
CHOICES = "choices.toml"
LIMITS = "limits.toml"
ISIN = "isin.toml"
FUND_FAMILIES = "families/fund.toml"
INDEX_PROVIDERS = "families/index.toml"
TICKERS = "tickers.toml"
SCREENER = "screener.toml"
METRICS = "metrics.toml"
CACHES = "caches.toml"


@cache
def read_toml(name: str) -> dict[str, Any]:
    """Return a TOML file in ``config/``, read once. Treat the result as read-only."""
    return tomllib.loads((CONFIG_DIR / name).read_text(encoding="utf-8"))


def get(section: str, model: type | None = None, file: str = CHOICES) -> tuple[Any, ...]:
    """Return the entries of a list of tables as a tuple.

    Each entry is built with ``model(**entry)`` if a model is given.
    """
    entries = read_toml(file)[section]
    return tuple(model(**entry) if model else entry for entry in entries)


def section(name: str, file: str = LIMITS) -> Any:
    """Return one table of a TOML file as it is, such as the limits of an account."""
    return read_toml(file)[name]


def path(name: str) -> Path:
    """Return the location of a file in ``data/``."""
    return DATA_DIR / name


def read_text(name: str) -> str:
    """Return the text of a file in ``data/``."""
    return path(name).read_text(encoding="utf-8")


@cache
def read_json(name: str) -> Any:
    """Return a JSON file in ``data/``, read once. Treat the result as read-only."""
    return json.loads(read_text(name))


def read_template(name: str) -> str:
    """Return the text of a file in ``templates/``."""
    return (TEMPLATES_DIR / name).read_text(encoding="utf-8")
