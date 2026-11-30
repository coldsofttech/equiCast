import sqlite3
import threading
from contextlib import closing
from pathlib import Path

import pytest
from sqlalchemy import select, text
from sqlalchemy.orm import Session

from equicast_screener.db import ScreenerDatabase
from equicast_screener.db import database as database_module
from equicast_screener.db.models import InstrumentTable, MetaTable
from equicast_screener.errors import ScreenerDatabaseError


@pytest.fixture
def db(tmp_path: Path) -> ScreenerDatabase:
    return ScreenerDatabase(tmp_path / "cache" / "screener.db")


def test_creates_the_file_and_its_folder(tmp_path: Path) -> None:
    path = tmp_path / "nested" / "screener.db"

    database = ScreenerDatabase(path)

    assert database.path == path
    assert path.is_file()


def test_migrates_to_the_latest_schema(db: ScreenerDatabase) -> None:
    with db.engine.connect() as connection:
        tables = {
            row[0]
            for row in connection.execute(text("SELECT name FROM sqlite_master WHERE type='table'"))
        }

    assert {"instruments", "meta", "alembic_version"} <= tables


def test_uses_write_ahead_logging(db: ScreenerDatabase) -> None:
    with db.engine.connect() as connection:
        mode = connection.execute(text("PRAGMA journal_mode")).scalar()

    assert mode == "wal"


def test_session_keeps_objects_usable_after_commit(db: ScreenerDatabase) -> None:
    with db.session() as session:
        assert isinstance(session, Session)
        meta = MetaTable(key="mode", value="daily")
        session.add(meta)
        session.commit()

        assert meta.value == "daily"


def test_session_data_is_stored(db: ScreenerDatabase) -> None:
    with db.session() as session:
        session.add(MetaTable(key="mode", value="daily"))
        session.commit()

    with db.session() as session:
        assert session.scalars(select(MetaTable.value)).all() == ["daily"]


def test_reopening_keeps_the_data(tmp_path: Path) -> None:
    path = tmp_path / "screener.db"
    with ScreenerDatabase(path).session() as session:
        session.add(MetaTable(key="mode", value="daily"))
        session.commit()

    with ScreenerDatabase(path).session() as session:
        assert session.get(MetaTable, "mode") is not None


def test_file_from_before_alembic_is_recreated(tmp_path: Path) -> None:
    path = tmp_path / "screener.db"
    with closing(sqlite3.connect(path)) as connection, connection:
        connection.execute("CREATE TABLE instruments (symbol TEXT)")
        connection.execute("INSERT INTO instruments VALUES ('OLD')")
        connection.execute("CREATE TABLE meta (key TEXT)")

    database = ScreenerDatabase(path)

    with database.session() as session:
        assert session.scalars(select(InstrumentTable)).all() == []
        assert session.scalars(select(MetaTable)).all() == []


def test_unopenable_file_raises_screener_error(tmp_path: Path) -> None:
    with pytest.raises(ScreenerDatabaseError, match="cannot open the Screener's data"):
        ScreenerDatabase(tmp_path)


def test_migrate_lock_is_one_shared_lock() -> None:
    lock = database_module._migrate_lock()

    assert lock is database_module._migrate_lock()
    assert isinstance(lock, type(threading.Lock()))
