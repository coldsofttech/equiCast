"""Clearing and compacting the file, and the notes kept in it."""

from __future__ import annotations

from equicast_screener._store._facade._connection import _Connection


class _Maintenance(_Connection):
    """Clearing and compacting the file, and the notes kept in it."""

    def clear(self) -> None:
        """Forget every security and when the last refresh finished, keeping the settings."""
        from equicast_screener._store._meta import _clear

        with self._connect() as db:
            _clear(db)
        # The rows are gone once committed; now the file can shrink.
        self._reclaim()

    def checkpoint(self) -> None:
        """Empty the write-ahead log into the database file; nothing happens if it is not open.

        Called when a refresh ends and when the app closes. A failure is only logged: it does not
        lose data, the log is just left to SQLite.
        """
        self._maintain("checkpoint")

    def _reclaim(self) -> None:
        self._maintain("reclaim")

    def _maintain(self, action: str) -> None:
        from sqlalchemy.exc import SQLAlchemyError

        from equicast_screener._logs import _logger

        database = self._database
        if database is None or not self._path.exists():
            return  # never opened, or deleted: do not make an empty file just to tidy it
        try:
            getattr(database, action)()
        except SQLAlchemyError:
            _logger.warning("cache.db %s failed (%s)", action, self._path, exc_info=True)

    def _get_meta(self, key: str) -> str | None:
        """Return a stored setting or timestamp, or ``None`` if it was never set."""
        from equicast_screener._store._meta import _get_meta

        with self._connect() as db:
            return _get_meta(db, key)

    def _set_meta(self, key: str, value: str) -> None:
        """Store a setting or timestamp."""
        from equicast_screener._store._meta import _set_meta

        with self._connect() as db:
            _set_meta(db, key, value)
