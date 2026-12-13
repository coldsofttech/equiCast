"""Read the files shipped with the package: ``config/`` (TOML), ``data/`` and ``templates/``."""

from __future__ import annotations

from functools import cache
from pathlib import Path
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from typing import Any

_CONFIG_DIR = Path(__file__).parent
_DATA_DIR = _CONFIG_DIR.parent / "data"
_TEMPLATES_DIR = _CONFIG_DIR.parent / "templates"
_USERS = "users.core.toml"
_ACCOUNTS = "accounts.core.toml"
_PIES = "pies.core.toml"
_HOLDINGS = "holdings.core.toml"
_PREFERENCES = "preferences.core.toml"
_MARKET = "market.core.toml"
_ISIN = "isin.core.toml"
_TICKERS = "tickers.core.toml"
_FUND_FAMILIES = "fund-families.core.toml"
_INDEX_PROVIDERS = "index-providers.core.toml"
_LOGGING = "logging.core.toml"
_PATHS = "paths.core.toml"
_IMPORTS = "imports.core.toml"
_FIGURES = "figures.core.toml"
_SYNC = "sync.core.toml"
_DIVERSIFICATION = "diversification.core.toml"
_RISK = "risk.core.toml"


@cache
def _read_toml(name: str) -> dict[str, Any]:
    """Return a TOML file in ``config/``, read once. Treat the result as read-only."""
    import tomllib

    return tomllib.loads((_CONFIG_DIR / name).read_text(encoding="utf-8"))


def _section(name: str, file: str) -> Any:
    """Return one table of a TOML file as it is, such as the limits of an account."""
    return _read_toml(file)[name]


def _path(name: str) -> Path:
    """Return the location of a file in ``data/``."""
    return _DATA_DIR / name


def _read_text(name: str) -> str:
    """Return the text of a file in ``data/``."""
    return _path(name).read_text(encoding="utf-8")


@cache
def _read_json(name: str) -> Any:
    """Return a JSON file in ``data/``, read once. Treat the result as read-only."""
    import json

    return json.loads(_read_text(name))


def _read_template(name: str) -> str:
    """Return the text of a file in ``templates/``."""
    return (_TEMPLATES_DIR / name).read_text(encoding="utf-8")
