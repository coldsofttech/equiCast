"""The SQLite file: creates it and its tables, and hands out connections."""

import sqlite3
from contextlib import closing
from pathlib import Path

from equicast.db.paths import default_db_path

_SCHEMA = (
    "CREATE TABLE IF NOT EXISTS users ("
    "id INTEGER PRIMARY KEY AUTOINCREMENT, "
    "username TEXT NOT NULL UNIQUE COLLATE NOCASE, "
    "salt BLOB NOT NULL, "
    "password_hash BLOB NOT NULL)"
)


class Database:
    """Create the database on first use."""

    def __init__(self, path: Path | None = None) -> None:
        self._path = path or default_db_path()
        self._path.parent.mkdir(parents=True, exist_ok=True)
        with self.connect() as db:
            db.execute(_SCHEMA)

    @property
    def path(self) -> Path:
        """Location of the database file."""
        return self._path

    def connect(self) -> "closing[sqlite3.Connection]":
        """Open a connection that is closed when its ``with`` block ends."""
        return closing(sqlite3.connect(self._path))
