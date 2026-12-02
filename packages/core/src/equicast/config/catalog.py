"""Read the files shipped with the package: ``config/`` (TOML), ``data/`` and ``templates/``."""

from __future__ import annotations

from functools import cache
from pathlib import Path
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from typing import Any

CONFIG_DIR = Path(__file__).parent
DATA_DIR = CONFIG_DIR.parent / "data"
TEMPLATES_DIR = CONFIG_DIR.parent / "templates"
USERS = "users.core.toml"
ACCOUNTS = "accounts.core.toml"
PIES = "pies.core.toml"
HOLDINGS = "holdings.core.toml"
PREFERENCES = "preferences.core.toml"
MARKET = "market.core.toml"
ISIN = "isin.core.toml"
TICKERS = "tickers.core.toml"
FUND_FAMILIES = "fund-families.core.toml"
INDEX_PROVIDERS = "index-providers.core.toml"
LOGGING = "logging.core.toml"
PATHS = "paths.core.toml"


@cache
def read_toml(name: str) -> dict[str, Any]:
    """Return a TOML file in ``config/``, read once. Treat the result as read-only."""
    import tomllib

    return tomllib.loads((CONFIG_DIR / name).read_text(encoding="utf-8"))


def section(name: str, file: str) -> Any:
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
    import json

    return json.loads(read_text(name))


def read_template(name: str) -> str:
    """Return the text of a file in ``templates/``."""
    return (TEMPLATES_DIR / name).read_text(encoding="utf-8")
