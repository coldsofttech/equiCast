"""The Screener's SQLite file: creates it, brings its tables up to date and hands out sessions."""

from __future__ import annotations

from typing import TYPE_CHECKING

from equicast._db._sqlite import (
    _INCREMENTAL as _INCREMENTAL,
)
from equicast._db._sqlite import (
    _migrate_lock as _migrate_lock,
)
from equicast._db._sqlite import (
    _SqliteDatabase,
)

if TYPE_CHECKING:
    import logging


class _ScreenerDatabase(_SqliteDatabase):
    """Create the database on first use and migrate it to the latest schema."""

    _file_name = "cache.db"
    _marker_table = "instruments"
    _legacy_tables = frozenset({"instruments", "meta"})
    _open_failure = "cannot open the Screener's data"

    def _busy_timeout(self) -> float:
        from equicast.screener._config import _settings

        seconds: float = _settings()["database"]["busy_timeout_seconds"]
        return seconds

    def _script_location(self) -> str:
        from pathlib import Path

        return str(Path(__file__).parent / "_migrations")

    def _log(self) -> logging.Logger:
        from equicast.screener._logs import _logger

        return _logger

    def _error(self, message: str) -> Exception:
        from equicast.errors._screener import ScreenerDatabaseError

        return ScreenerDatabaseError(message)
