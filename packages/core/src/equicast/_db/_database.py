"""The SQLite file: creates it, brings its tables up to date and hands out sessions."""

from __future__ import annotations

from typing import TYPE_CHECKING

if TYPE_CHECKING:
    import threading
    from pathlib import Path

    from sqlalchemy import Engine
    from sqlalchemy.orm import Session

_BASELINE = "0001"
# Databases from before Alembic recorded their version in ``PRAGMA user_version``.
_PRE_ALEMBIC_VERSION = 4
_locks: dict[str, threading.Lock] = {}


def _migrate_lock() -> threading.Lock:
    """Return the lock for migrating, created on first use.

    Alembic keeps its state in module globals, so only one thread may migrate at a time.
    """
    import threading

    # ``setdefault`` is atomic, so threads racing on the first call still share one lock.
    return _locks.setdefault("migrate", threading.Lock())


class Database:
    """Create the database on first use and migrate it to the latest schema."""

    def __init__(self, path: Path | None = None) -> None:
        from sqlalchemy import create_engine
        from sqlalchemy.pool import NullPool

        from equicast._db._paths import default_db_path

        self._path = path or default_db_path()
        self._path.parent.mkdir(parents=True, exist_ok=True)
        # No pool: a connection is closed as soon as its session ends, so nothing is left open
        # and the file can be deleted at any time (Windows will not delete an open one).
        self._engine = create_engine(f"sqlite:///{self._path}", poolclass=NullPool)
        self._migrate()

    @classmethod
    def of(cls, source: Path | Database | None = None) -> Database:
        """Return ``source`` if it is already a database, otherwise open the file at ``source``."""
        return source if isinstance(source, Database) else cls(source)

    @property
    def path(self) -> Path:
        """Location of the database file."""
        return self._path

    @property
    def engine(self) -> Engine:
        """The SQLAlchemy engine for the file."""
        return self._engine

    def session(self) -> Session:
        """Open a session; use it in a ``with`` block so it is closed afterwards."""
        from sqlalchemy.orm import Session

        return Session(self._engine, expire_on_commit=False)

    def _migrate(self) -> None:
        """Bring the file up to the latest schema.

        Raises:
            DatabaseError: If the file cannot be opened or migrated.
        """
        from pathlib import Path

        from alembic import command
        from alembic.config import Config
        from sqlalchemy import MetaData, Table, inspect
        from sqlalchemy.exc import SQLAlchemyError

        from equicast._logs import _logger
        from equicast.errors import DatabaseError

        config = Config()
        config.set_main_option("script_location", str(Path(__file__).parent / "_migrations"))
        try:
            with _migrate_lock(), self._engine.begin() as connection:
                config.attributes["connection"] = connection
                tables = set(inspect(connection).get_table_names())
                if "alembic_version" not in tables and tables & {"users", "accounts"}:
                    version = connection.exec_driver_sql("PRAGMA user_version").scalar() or 0
                    if version >= _PRE_ALEMBIC_VERSION:
                        command.stamp(config, _BASELINE)
                    else:
                        # Older, unversioned layouts were never migrated: they are recreated.
                        for table in ("users", "accounts"):
                            Table(table, MetaData()).drop(connection, checkfirst=True)
                command.upgrade(config, "head")
        except SQLAlchemyError as exc:
            _logger.exception("cannot open or migrate the database %s", self._path)
            raise DatabaseError(f"cannot open the database: {exc}") from exc
