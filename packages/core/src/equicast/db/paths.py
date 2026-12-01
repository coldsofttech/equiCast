"""Where the database lives."""

import os
from pathlib import Path

COMPANY_DIR = "ColdSoft Technologies"
APP_DIR = "equiCast"
DB_NAME = "equiCast.db"
LOG_DIR = "logs"


def default_db_path() -> Path:
    """Return ``<local app data>/ColdSoft Technologies/equiCast/equiCast.db``."""
    base = os.environ.get("LOCALAPPDATA") or str(Path.home() / ".local" / "share")
    return Path(base) / COMPANY_DIR / APP_DIR / DB_NAME


def default_log_dir() -> Path:
    """Return ``<local app data>/ColdSoft Technologies/equiCast/logs``."""
    return default_db_path().parent / LOG_DIR
