"""Settings that belong to the whole app, not to an account."""

from __future__ import annotations

from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from pathlib import Path


class AppSettingsStore:
    """The log level and the log files; shared by every account."""

    def __init__(self, path: Path | None = None) -> None:
        from equicast.db import AppSettingsRepository, Database

        self._settings = AppSettingsRepository(Database(path))

    @property
    def log_level(self) -> str:
        """Return the level core, the API and the desktop UI log at: WARNING, INFO or DEBUG."""
        from equicast.logs import DEFAULT_LOG_LEVEL, LOG_LEVELS

        stored = self._settings.get(self._key())
        return stored if stored in LOG_LEVELS else DEFAULT_LOG_LEVEL

    def set_log_level(self, level: str) -> None:
        """Choose the log level and apply it at once, with no restart.

        Raises:
            ValidationError: If the level is not one of WARNING, INFO or DEBUG.
        """
        from equicast.errors import ValidationError
        from equicast.logs import LOG_LEVELS, apply_level

        if level not in LOG_LEVELS:
            raise ValidationError(f"log level must be one of: {', '.join(LOG_LEVELS)}")
        self._settings.set(self._key(), level)
        apply_level(level)

    @staticmethod
    def _key() -> str:
        from equicast.config import catalog

        key: str = catalog.section("logging", catalog.LOGGING)["settings_key"]
        return key

    def delete_logs(self) -> None:
        """Remove the rotated backups and empty the active log files."""
        from equicast.logs import delete_logs

        delete_logs()
