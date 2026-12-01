"""Settings that belong to the whole app, not to an account."""

from pathlib import Path

from equicast.db import AppSettingsRepository, Database
from equicast.errors import ValidationError
from equicast.logs import DEFAULT_LOG_LEVEL, LOG_LEVELS, apply_level, delete_logs

_LOG_LEVEL_KEY = "log_level"


class AppSettingsStore:
    """The log level and the log files; shared by every account."""

    def __init__(self, path: Path | None = None) -> None:
        self._settings = AppSettingsRepository(Database(path))

    @property
    def log_level(self) -> str:
        """Return the level core, the API and the desktop UI log at: WARNING, INFO or DEBUG."""
        stored = self._settings.get(_LOG_LEVEL_KEY)
        return stored if stored in LOG_LEVELS else DEFAULT_LOG_LEVEL

    def set_log_level(self, level: str) -> None:
        """Choose the log level and apply it at once, with no restart.

        Raises:
            ValidationError: If the level is not one of WARNING, INFO or DEBUG.
        """
        if level not in LOG_LEVELS:
            raise ValidationError(f"log level must be one of: {', '.join(LOG_LEVELS)}")
        self._settings.set(_LOG_LEVEL_KEY, level)
        apply_level(level)

    def delete_logs(self) -> None:
        """Remove the rotated backups and empty the active log files."""
        delete_logs()
