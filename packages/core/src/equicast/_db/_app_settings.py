"""Reads and writes of the ``app_settings`` table."""

from __future__ import annotations

from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from equicast._db._database import Database


class AppSettingsRepository:
    """Store settings that apply to the whole app."""

    def __init__(self, database: Database) -> None:
        self._database = database

    def get(self, key: str) -> str | None:
        """Return the value stored under a key, or ``None``."""
        from equicast._db.models import AppSettingTable

        with self._database.session() as session:
            row = session.get(AppSettingTable, key)
            return row.value if row else None

    def set(self, key: str, value: str) -> None:
        """Store a value under a key, replacing any earlier one."""
        from equicast._db.models import AppSettingTable

        with self._database.session() as session:
            row = session.get(AppSettingTable, key)
            if row is None:
                session.add(AppSettingTable(key=key, value=value))
            else:
                row.value = value
            session.commit()
