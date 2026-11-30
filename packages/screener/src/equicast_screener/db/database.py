"""The Screener's SQLite file: creates it, brings its tables up to date and hands out sessions."""

from __future__ import annotations

from functools import cache
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    import threading
    from pathlib import Path

    from sqlalchemy import Engine
    from sqlalchemy.orm import Session


@cache
def _migrate_lock() -> threading.Lock:
    """Alembic keeps its state in module globals, so only one thread may migrate at a time."""
    import threading

    return threading.Lock()


class ScreenerDatabase:
    """Create the Screener's database on first use and migrate it to the latest schema."""

    def __init__(self, path: Path) -> None:
        from sqlalchemy import create_engine, event
        from sqlalchemy.pool import NullPool

        self._path = path
        self._path.parent.mkdir(parents=True, exist_ok=True)
        # No pool: a connection is closed as soon as its session ends, so nothing is left open
        # and the file can be deleted at any time (Windows will not delete an open one).
        self._engine = create_engine(
            f"sqlite:///{path}", connect_args={"timeout": 30}, poolclass=NullPool
        )
        event.listen(self._engine, "connect", _write_ahead_log)
        self._migrate()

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
            ScreenerDatabaseError: If the file cannot be opened or migrated.
        """
        from pathlib import Path

        from alembic import command
        from alembic.config import Config
        from sqlalchemy import inspect, text
        from sqlalchemy.exc import SQLAlchemyError

        from equicast_screener.errors import ScreenerDatabaseError
        from equicast_screener.logs import logger

        config = Config()
        config.set_main_option("script_location", str(Path(__file__).parent / "migrations"))
        try:
            with _migrate_lock(), self._engine.begin() as connection:
                config.attributes["connection"] = connection
                tables = set(inspect(connection).get_table_names())
                if "alembic_version" not in tables:
                    # Everything in here can be fetched again, so a file from before Alembic
                    # is recreated rather than upgraded.
                    for table in tables & {"instruments", "meta"}:
                        connection.execute(text(f"DROP TABLE {table}"))
                command.upgrade(config, "head")
        except SQLAlchemyError as exc:
            logger.exception("cannot open or migrate the database %s", self._path)
            raise ScreenerDatabaseError(f"cannot open the Screener's data: {exc}") from exc


def _write_ahead_log(connection: object, _record: object) -> None:
    cursor = connection.cursor()  # type: ignore[attr-defined]
    cursor.execute("PRAGMA journal_mode=WAL")
    cursor.close()
