"""Settings that belong to the whole app, not to an account."""

from __future__ import annotations

from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from pathlib import Path

    from equicast._db._database import Database


class _AppSettingsStore:
    """The log level and the log files; shared by every account."""

    def __init__(self, path: Path | Database | None = None) -> None:
        from equicast._db import AppSettingsRepository, Database

        self._settings = AppSettingsRepository(Database.of(path))

    @property
    def log_level(self) -> str:
        """Return the level core, the API and the desktop UI log at: WARNING, INFO or DEBUG."""
        from equicast._logs import DEFAULT_LOG_LEVEL, LOG_LEVELS

        stored = self._settings.get(self._key())
        return stored if stored in LOG_LEVELS else DEFAULT_LOG_LEVEL

    def set_log_level(self, level: str) -> None:
        """Choose the log level and apply it at once, with no restart.

        Raises:
            ValidationError: If the level is not one of WARNING, INFO or DEBUG.
        """
        from equicast._logs import LOG_LEVELS, _apply_level
        from equicast.errors import ValidationError

        if level not in LOG_LEVELS:
            raise ValidationError(f"log level must be one of: {', '.join(LOG_LEVELS)}")
        self._settings.set(self._key(), level)
        _apply_level(level)

    @staticmethod
    def _key() -> str:
        from equicast._config import _catalog as catalog

        key: str = catalog._section("logging", catalog._LOGGING)["settings_key"]
        return key

    def delete_logs(self) -> None:
        """Remove the rotated backups and empty the active log files."""
        from equicast._logs import _delete_logs

        _delete_logs()
