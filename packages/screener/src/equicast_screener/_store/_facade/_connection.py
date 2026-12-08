"""Opening the database file, and noticing when it was deleted."""

from __future__ import annotations

from contextlib import contextmanager
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from collections.abc import Generator
    from pathlib import Path

    from sqlalchemy.orm import Session

    from equicast_screener._db import _ScreenerDatabase


class _Connection:
    """Opening the database file, and noticing when it was deleted."""

    def __init__(self, path: Path) -> None:
        import threading

        self._path = path
        self._database: _ScreenerDatabase | None = None
        self._lock = threading.Lock()
        self._recreated = False
        self._generation = 0

    @contextmanager
    def _connect(self) -> Generator[Session]:
        from sqlalchemy.exc import SQLAlchemyError

        from equicast_screener._errors import ScreenerDatabaseError
        from equicast_screener._logs import _logger

        with self._lock:
            database = self._open()
        with database.session() as session:
            try:
                yield session
                session.commit()
            except SQLAlchemyError as exc:
                _logger.exception("cache.db operation failed (%s)", self._path)
                raise ScreenerDatabaseError(f"the Screener's data failed: {exc}") from exc

    def _open(self) -> _ScreenerDatabase:
        """Return the database, made afresh if its file was deleted (the lock is held)."""
        from equicast_screener._db import _ScreenerDatabase

        if self._database is None:
            self._database = _ScreenerDatabase(self._path)
        elif self._database.ensure():
            self._recreated = True
            self._generation += 1
        return self._database

    def _ensure(self) -> None:
        """Make the file afresh now if it was deleted, so ``_generation`` is up to date."""
        with self._lock:
            self._open()

    def _take_recreated(self) -> bool:
        """Return whether the file was found deleted and made afresh since this was last asked."""
        with self._lock:
            recreated, self._recreated = self._recreated, False
        return recreated
