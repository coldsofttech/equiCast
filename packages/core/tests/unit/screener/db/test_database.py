import sqlite3
import threading
from contextlib import closing
from pathlib import Path

import pytest
from sqlalchemy import delete, select, text
from sqlalchemy.orm import Session

from equicast.errors._screener import ScreenerDatabaseError
from equicast.screener._db import _database as database_module
from equicast.screener._db import _ScreenerDatabase
from equicast.screener._db._models import _InstrumentTable, _MetaTable


@pytest.fixture
def db(tmp_path: Path) -> _ScreenerDatabase:
    return _ScreenerDatabase(tmp_path / "cache" / "screener.db")


def test_creates_the_file_and_its_folder(tmp_path: Path) -> None:
    path = tmp_path / "nested" / "screener.db"

    database = _ScreenerDatabase(path)

    assert database.path == path
    assert path.is_file()


def test_migrates_to_the_latest_schema(db: _ScreenerDatabase) -> None:
    with db.engine.connect() as connection:
        tables = {
            row[0]
            for row in connection.execute(text("SELECT name FROM sqlite_master WHERE type='table'"))
        }

    assert {"instruments", "meta", "alembic_version"} <= tables


def test_uses_write_ahead_logging(db: _ScreenerDatabase) -> None:
    with db.engine.connect() as connection:
        mode = connection.execute(text("PRAGMA journal_mode")).scalar()

    assert mode == "wal"


def test_session_keeps_objects_usable_after_commit(db: _ScreenerDatabase) -> None:
    with db.session() as session:
        assert isinstance(session, Session)
        meta = _MetaTable(key="mode", value="daily")
        session.add(meta)
        session.commit()

        assert meta.value == "daily"


def test_session_data_is_stored(db: _ScreenerDatabase) -> None:
    with db.session() as session:
        session.add(_MetaTable(key="mode", value="daily"))
        session.commit()

    with db.session() as session:
        assert session.scalars(select(_MetaTable.value)).all() == ["daily"]


def test_reopening_keeps_the_data(tmp_path: Path) -> None:
    path = tmp_path / "screener.db"
    with _ScreenerDatabase(path).session() as session:
        session.add(_MetaTable(key="mode", value="daily"))
        session.commit()

    with _ScreenerDatabase(path).session() as session:
        assert session.get(_MetaTable, "mode") is not None


def test_file_from_before_alembic_is_recreated(tmp_path: Path) -> None:
    path = tmp_path / "screener.db"
    with closing(sqlite3.connect(path)) as connection, connection:
        connection.execute("CREATE TABLE instruments (symbol TEXT)")
        connection.execute("INSERT INTO instruments VALUES ('OLD')")
        connection.execute("CREATE TABLE meta (key TEXT)")

    database = _ScreenerDatabase(path)

    with database.session() as session:
        assert session.scalars(select(_InstrumentTable)).all() == []
        assert session.scalars(select(_MetaTable)).all() == []


def test_unopenable_file_raises_screener_error(tmp_path: Path) -> None:
    with pytest.raises(ScreenerDatabaseError, match="cannot open the Screener's data"):
        _ScreenerDatabase(tmp_path)


def test_migrate_lock_is_one_shared_lock() -> None:
    lock = database_module._migrate_lock()

    assert lock is database_module._migrate_lock()
    assert isinstance(lock, type(threading.Lock()))


def _auto_vacuum(path: Path) -> int:
    with closing(sqlite3.connect(path)) as connection:
        return int(connection.execute("PRAGMA auto_vacuum").fetchone()[0])


def test_a_new_file_gives_back_freed_space_on_request(tmp_path: Path) -> None:
    path = tmp_path / "screener.db"

    _ScreenerDatabase(path)

    assert _auto_vacuum(path) == database_module._INCREMENTAL


def test_a_file_from_before_incremental_vacuum_is_vacuumed_once(tmp_path: Path) -> None:
    path = tmp_path / "screener.db"
    _ScreenerDatabase(path)
    with closing(sqlite3.connect(path)) as connection:
        connection.execute("PRAGMA auto_vacuum=NONE")
        connection.execute("VACUUM")
    assert _auto_vacuum(path) == 0

    _ScreenerDatabase(path)

    assert _auto_vacuum(path) == database_module._INCREMENTAL


def test_a_failed_vacuum_does_not_stop_the_file_opening(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    from sqlalchemy.exc import OperationalError

    def busy(self: _ScreenerDatabase) -> None:
        raise OperationalError("VACUUM", {}, Exception("database is locked"))

    path = tmp_path / "screener.db"
    original = _ScreenerDatabase._enable_incremental_vacuum
    monkeypatch.setattr(_ScreenerDatabase, "_enable_incremental_vacuum", busy)
    with pytest.raises(OperationalError):
        _ScreenerDatabase(path)
    monkeypatch.setattr(_ScreenerDatabase, "_enable_incremental_vacuum", original)

    assert _ScreenerDatabase(path).path == path


def test_checkpoint_empties_the_write_ahead_log(db: _ScreenerDatabase) -> None:
    held = sqlite3.connect(db.path)  # keeps the log from being removed when the last one closes
    held.execute("PRAGMA journal_mode").fetchall()
    try:
        with db.session() as session:
            session.add_all(_MetaTable(key=f"k{n}", value="x" * 500) for n in range(200))
            session.commit()
        log = db.path.with_name(db.path.name + "-wal")
        assert log.stat().st_size > 0

        db.checkpoint()

        assert log.stat().st_size == 0
    finally:
        held.close()


def test_reclaim_shrinks_the_file_after_a_delete(db: _ScreenerDatabase) -> None:
    with db.session() as session:
        session.add_all(_MetaTable(key=f"k{n}", value="x" * 2000) for n in range(500))
        session.commit()
    db.checkpoint()
    big = db.path.stat().st_size

    with db.session() as session:
        session.execute(delete(_MetaTable))
        session.commit()
    db.checkpoint()
    assert db.path.stat().st_size == big

    db.reclaim()

    assert db.path.stat().st_size < big / 2
