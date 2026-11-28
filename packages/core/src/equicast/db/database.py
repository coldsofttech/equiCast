"""The SQLite file: creates it and its tables, and hands out connections."""

import sqlite3
from contextlib import closing
from pathlib import Path

from equicast.db.paths import default_db_path

# Bump when the table changes. An older database is dropped and recreated, not migrated.
_SCHEMA_VERSION = 4
_TABLES = ("users", "accounts")
_SCHEMA = (
    "CREATE TABLE IF NOT EXISTS users ("
    "id INTEGER PRIMARY KEY AUTOINCREMENT, "
    "username TEXT NOT NULL UNIQUE COLLATE NOCASE, "
    "salt BLOB NOT NULL, "
    "password_hash BLOB NOT NULL, "
    "first_name TEXT NOT NULL DEFAULT '', "
    "last_name TEXT NOT NULL DEFAULT '', "
    "picture BLOB, "
    "picture_type TEXT, "
    "currency TEXT NOT NULL DEFAULT 'GBP', "
    "transaction_type TEXT NOT NULL DEFAULT 'average_cost', "
    "tax_residency TEXT NOT NULL DEFAULT 'UK', "
    "income_tax_band TEXT NOT NULL DEFAULT 'basic')",
    "CREATE TABLE IF NOT EXISTS accounts ("
    "id INTEGER PRIMARY KEY AUTOINCREMENT, "
    "user_id INTEGER NOT NULL, "
    "name TEXT NOT NULL COLLATE NOCASE, "
    "account_type TEXT NOT NULL, "
    "description TEXT NOT NULL DEFAULT '', "
    "vendor TEXT NOT NULL DEFAULT '', "
    "icon TEXT, "
    "UNIQUE (user_id, name))",
)


class Database:
    """Create the database on first use."""

    def __init__(self, path: Path | None = None) -> None:
        self._path = path or default_db_path()
        self._path.parent.mkdir(parents=True, exist_ok=True)
        with self.connect() as db:
            if db.execute("PRAGMA user_version").fetchone()[0] < _SCHEMA_VERSION:
                for table in _TABLES:
                    db.execute(f"DROP TABLE IF EXISTS {table}")
                db.execute(f"PRAGMA user_version = {_SCHEMA_VERSION}")
            for statement in _SCHEMA:
                db.execute(statement)

    @property
    def path(self) -> Path:
        """Location of the database file."""
        return self._path

    def connect(self) -> "closing[sqlite3.Connection]":
        """Open a connection that is closed when its ``with`` block ends."""
        return closing(sqlite3.connect(self._path))
