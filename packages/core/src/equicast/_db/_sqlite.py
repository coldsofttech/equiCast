"""Shared base of the market and Screener SQLite files: create, migrate and vacuum."""

from __future__ import annotations

from functools import cache
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    import logging
    import threading
    from pathlib import Path

    from sqlalchemy import Engine
    from sqlalchemy.orm import Session


# SQLite's value for ``PRAGMA auto_vacuum`` that frees pages only when asked.
_INCREMENTAL = 2


@cache
def _migrate_lock() -> threading.Lock:
    """Alembic keeps its state in module globals, so only one thread may migrate at a time."""
    import threading

    return threading.Lock()


class _SqliteDatabase:
    """Create a SQLite database on first use and migrate it to the latest schema.

    A subclass names its file, tables, migrations, logger and error through the hooks below.
    """

    _file_name: str  # shown in the log when the file is recreated
    _marker_table: str  # a table that exists only once the schema has been created
    _legacy_tables: frozenset[str]  # tables from before Alembic, dropped so the file is rebuilt
    _open_failure: str  # start of the error message when the file cannot be opened

    def _busy_timeout(self) -> float:
        """Seconds to wait for a lock held by another connection."""
        raise NotImplementedError

    def _script_location(self) -> str:
        """Folder with the Alembic migrations."""
        raise NotImplementedError

    def _log(self) -> logging.Logger:
        """The logger of the owning package."""
        raise NotImplementedError

    def _error(self, message: str) -> Exception:
        """The package's database error for ``message``."""
        raise NotImplementedError

    def __init__(self, path: Path) -> None:
        from sqlalchemy import create_engine, event
        from sqlalchemy.pool import NullPool

        timeout = self._busy_timeout()
        self._path = path
        self._path.parent.mkdir(parents=True, exist_ok=True)
        # No pool: a connection is closed as soon as its session ends, so nothing is left open
        # and the file can be deleted at any time (Windows will not delete an open one).
        self._engine = create_engine(
            f"sqlite:///{path}", connect_args={"timeout": timeout}, poolclass=NullPool
        )
        event.listen(self._engine, "connect", _write_ahead_log)
        self._migrate()
        self._enable_incremental_vacuum()

    @property
    def path(self) -> Path:
        """Location of the database file."""
        return self._path

    @property
    def engine(self) -> Engine:
        """The SQLAlchemy engine for the file."""
        return self._engine

    def session(self) -> Session:
        """Open a session; a ``with`` block commits it, or rolls back if the block raises."""
        from equicast._db._session import _open_session

        return _open_session(self._engine)

    def ensure(self) -> bool:
        """Recreate the file and its tables if they were deleted since they were made.

        Nothing is kept in the file that cannot be fetched again, so a missing file (or one a
        reconnect left empty) is made afresh and migrated, as on the first run. Stale ``-wal``
        and ``-shm`` files of a deleted database are removed first. Return whether it did.

        Raises:
            Exception: The package's database error if the file cannot be recreated.
        """
        from sqlalchemy.exc import SQLAlchemyError

        try:
            if self._path.is_file() and self._has_tables():
                return False
        except SQLAlchemyError:
            pass  # unreadable: fall through and rebuild it
        self._log().warning(
            "%s is missing or empty, recreating it (%s)", self._file_name, self._path
        )
        if not self._path.exists():
            for suffix in ("-wal", "-shm"):
                self._path.with_name(self._path.name + suffix).unlink(missing_ok=True)
        self._path.parent.mkdir(parents=True, exist_ok=True)
        self._migrate()
        self._enable_incremental_vacuum()
        return True

    def _has_tables(self) -> bool:
        with self._engine.connect() as connection:
            found = connection.exec_driver_sql(
                "SELECT 1 FROM sqlite_master WHERE type='table' AND name=?",
                (self._marker_table,),
            ).first()
        return found is not None

    def checkpoint(self) -> None:
        """Move the write-ahead log into the database file and empty it, so it stays small."""
        with self._engine.connect() as connection:
            connection.exec_driver_sql("PRAGMA wal_checkpoint(TRUNCATE)").fetchall()

    def reclaim(self) -> None:
        """Give the space of deleted rows back to the disk, which the file does not do by itself."""
        with self._engine.connect() as connection:
            # Each step frees one page, and executescript runs every step.
            cursor = connection.connection.cursor()
            try:
                cursor.executescript("PRAGMA incremental_vacuum")
            finally:
                cursor.close()
            connection.commit()
        self.checkpoint()

    def _enable_incremental_vacuum(self) -> None:
        """Make the file give back freed space on request (see :meth:`reclaim`).

        The setting only takes hold in a new file or after a ``VACUUM``, so a file made before it
        is vacuumed once, the first time it is opened. A failure only costs the saving.
        """
        from sqlalchemy.exc import SQLAlchemyError

        try:
            with self._engine.connect() as connection:
                if connection.exec_driver_sql("PRAGMA auto_vacuum").scalar() == _INCREMENTAL:
                    return
                connection.exec_driver_sql(f"PRAGMA auto_vacuum={_INCREMENTAL}")
                connection.exec_driver_sql("VACUUM")
                connection.commit()
        except SQLAlchemyError:
            self._log().warning(
                "cannot turn on incremental vacuum for %s", self._path, exc_info=True
            )

    def _migrate(self) -> None:
        """Bring the file up to the latest schema.

        Raises:
            Exception: The package's database error if the file cannot be opened or migrated.
        """
        from alembic import command
        from alembic.config import Config
        from sqlalchemy import MetaData, Table, inspect
        from sqlalchemy.exc import SQLAlchemyError

        config = Config()
        config.set_main_option("script_location", self._script_location())
        try:
            with _migrate_lock(), self._engine.begin() as connection:
                config.attributes["connection"] = connection
                tables = set(inspect(connection).get_table_names())
                if "alembic_version" not in tables:
                    # Everything in here can be fetched again, so a file from before Alembic
                    # is recreated rather than upgraded.
                    for table in tables & self._legacy_tables:
                        Table(table, MetaData()).drop(connection)
                command.upgrade(config, "head")
        except SQLAlchemyError as exc:
            self._log().exception("cannot open or migrate the database %s", self._path)
            raise self._error(f"{self._open_failure}: {exc}") from exc


def _write_ahead_log(connection: object, _record: object) -> None:
    cursor = connection.cursor()  # type: ignore[attr-defined]
    cursor.execute("PRAGMA journal_mode=WAL")
    cursor.close()
