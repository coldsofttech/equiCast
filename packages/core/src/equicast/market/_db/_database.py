"""The shared market SQLite file: creates it, updates its tables and hands out sessions."""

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


class _MarketDatabase(_SqliteDatabase):
    """Create the database on first use and migrate it to the latest schema."""

    _file_name = "market.db"
    _marker_table = "price_latest"
    _legacy_tables = frozenset({"meta"})
    _open_failure = "cannot open the market data"

    def _busy_timeout(self) -> float:
        from equicast._config import _catalog as catalog

        seconds: float = catalog._section("database", catalog._MARKET)["busy_timeout_seconds"]
        return seconds

    def _script_location(self) -> str:
        from pathlib import Path

        return str(Path(__file__).parent / "_migrations")

    def _log(self) -> logging.Logger:
        from equicast.market._logs import _logger

        return _logger

    def _error(self, message: str) -> Exception:
        from equicast.errors._market import MarketDatabaseError

        return MarketDatabaseError(message)
