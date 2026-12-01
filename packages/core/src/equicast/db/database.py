"""The SQLite file: creates it, brings its tables up to date and hands out sessions."""

import threading
from pathlib import Path

from sqlalchemy import Engine, create_engine, inspect, text
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import Session

from equicast.db.paths import default_db_path
from equicast.errors import DatabaseError
from equicast.logs import logger

MIGRATIONS = Path(__file__).parent / "migrations"
BASELINE = "0001"
# Databases from before Alembic recorded their version in ``PRAGMA user_version``.
_PRE_ALEMBIC_VERSION = 4
# Alembic keeps its state in module globals, so only one thread may migrate at a time.
_MIGRATE_LOCK = threading.Lock()


class Database:
    """Create the database on first use and migrate it to the latest schema."""

    def __init__(self, path: Path | None = None) -> None:
        self._path = path or default_db_path()
        self._path.parent.mkdir(parents=True, exist_ok=True)
        self._engine = create_engine(f"sqlite:///{self._path}")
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
        return Session(self._engine, expire_on_commit=False)

    def _migrate(self) -> None:
        """Bring the file up to the latest schema.

        Raises:
            DatabaseError: If the file cannot be opened or migrated.
        """
        from alembic import command
        from alembic.config import Config

        config = Config()
        config.set_main_option("script_location", str(MIGRATIONS))
        try:
            with _MIGRATE_LOCK, self._engine.begin() as connection:
                config.attributes["connection"] = connection
                tables = set(inspect(connection).get_table_names())
                if "alembic_version" not in tables and tables & {"users", "accounts"}:
                    version = connection.execute(text("PRAGMA user_version")).scalar() or 0
                    if version >= _PRE_ALEMBIC_VERSION:
                        command.stamp(config, BASELINE)
                    else:
                        # Older, unversioned layouts were never migrated: they are recreated.
                        for table in ("users", "accounts"):
                            connection.execute(text(f"DROP TABLE IF EXISTS {table}"))
                command.upgrade(config, "head")
        except SQLAlchemyError as exc:
            logger.exception("cannot open or migrate the database %s", self._path)
            raise DatabaseError(f"cannot open the database: {exc}") from exc
