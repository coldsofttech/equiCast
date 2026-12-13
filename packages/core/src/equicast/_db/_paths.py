"""Where the database lives."""

from __future__ import annotations

from typing import TYPE_CHECKING

from equicast._config import _catalog as catalog

if TYPE_CHECKING:
    from pathlib import Path

_PATHS = catalog._section("paths", catalog._PATHS)
_COMPANY_DIR: str = _PATHS["company_dir"]
_APP_DIR: str = _PATHS["app_dir"]
_DB_NAME: str = _PATHS["db_name"]
_LOG_DIR: str = _PATHS["log_dir"]


def default_db_path() -> Path:
    """Return ``<local app data>/ColdSoft Technologies/equiCast/equiCast.db``."""
    import os
    from pathlib import Path

    base = os.environ.get("LOCALAPPDATA") or str(Path.home() / ".local" / "share")
    return Path(base) / _COMPANY_DIR / _APP_DIR / _DB_NAME


def default_log_dir() -> Path:
    """Return ``<local app data>/ColdSoft Technologies/equiCast/logs``."""
    return default_db_path().parent / _LOG_DIR
