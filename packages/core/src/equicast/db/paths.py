"""Where the database lives."""

from __future__ import annotations

from typing import TYPE_CHECKING

from equicast.config import catalog

if TYPE_CHECKING:
    from pathlib import Path

_PATHS = catalog.section("paths", catalog.PATHS)
COMPANY_DIR: str = _PATHS["company_dir"]
APP_DIR: str = _PATHS["app_dir"]
DB_NAME: str = _PATHS["db_name"]
LOG_DIR: str = _PATHS["log_dir"]


def default_db_path() -> Path:
    """Return ``<local app data>/ColdSoft Technologies/equiCast/equiCast.db``."""
    import os
    from pathlib import Path

    base = os.environ.get("LOCALAPPDATA") or str(Path.home() / ".local" / "share")
    return Path(base) / COMPANY_DIR / APP_DIR / DB_NAME


def default_log_dir() -> Path:
    """Return ``<local app data>/ColdSoft Technologies/equiCast/logs``."""
    return default_db_path().parent / LOG_DIR
