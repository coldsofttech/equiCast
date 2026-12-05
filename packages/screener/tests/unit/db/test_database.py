import sqlite3
import threading
from contextlib import closing
from pathlib import Path

import pytest
from sqlalchemy import delete, select, text
from sqlalchemy.orm import Session

from equicast_screener.db import ScreenerDatabase
from equicast_screener.db import database as database_module
from equicast_screener.db.models import InstrumentTable, MetaTable
from equicast_screener.errors import ScreenerDatabaseError
from equicast_screener.store.chart import decode_chart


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


def _auto_vacuum(path: Path) -> int:
    with closing(sqlite3.connect(path)) as connection:
        return int(connection.execute("PRAGMA auto_vacuum").fetchone()[0])


def test_a_new_file_gives_back_freed_space_on_request(tmp_path: Path) -> None:
    path = tmp_path / "screener.db"

    ScreenerDatabase(path)

    assert _auto_vacuum(path) == database_module.INCREMENTAL


def test_a_file_from_before_incremental_vacuum_is_vacuumed_once(tmp_path: Path) -> None:
    path = tmp_path / "screener.db"
    ScreenerDatabase(path)
    with closing(sqlite3.connect(path)) as connection:
        connection.execute("PRAGMA auto_vacuum=NONE")
        connection.execute("VACUUM")
    assert _auto_vacuum(path) == 0

    ScreenerDatabase(path)

    assert _auto_vacuum(path) == database_module.INCREMENTAL


def test_a_failed_vacuum_does_not_stop_the_file_opening(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    from sqlalchemy.exc import OperationalError

    def busy(self: ScreenerDatabase) -> None:
        raise OperationalError("VACUUM", {}, Exception("database is locked"))

    path = tmp_path / "screener.db"
    original = ScreenerDatabase._enable_incremental_vacuum
    monkeypatch.setattr(ScreenerDatabase, "_enable_incremental_vacuum", busy)
    with pytest.raises(OperationalError):
        ScreenerDatabase(path)
    monkeypatch.setattr(ScreenerDatabase, "_enable_incremental_vacuum", original)

    assert ScreenerDatabase(path).path == path


def test_checkpoint_empties_the_write_ahead_log(db: ScreenerDatabase) -> None:
    held = sqlite3.connect(db.path)  # keeps the log from being removed when the last one closes
    held.execute("PRAGMA journal_mode").fetchall()
    try:
        with db.session() as session:
            session.add_all(MetaTable(key=f"k{n}", value="x" * 500) for n in range(200))
            session.commit()
        log = db.path.with_name(db.path.name + "-wal")
        assert log.stat().st_size > 0

        db.checkpoint()

        assert log.stat().st_size == 0
    finally:
        held.close()


def test_reclaim_shrinks_the_file_after_a_delete(db: ScreenerDatabase) -> None:
    with db.session() as session:
        session.add_all(MetaTable(key=f"k{n}", value="x" * 2000) for n in range(500))
        session.commit()
    db.checkpoint()
    big = db.path.stat().st_size

    with db.session() as session:
        session.execute(delete(MetaTable))
        session.commit()
    db.checkpoint()
    assert db.path.stat().st_size == big

    db.reclaim()

    assert db.path.stat().st_size < big / 2


def test_a_text_trend_is_carried_over_as_a_chart(tmp_path: Path) -> None:
    path = tmp_path / "screener.db"
    ScreenerDatabase(path)  # latest schema; go back to the one with the text trend
    with closing(sqlite3.connect(path)) as connection:
        connection.executescript(
            """
            DROP TABLE instruments;
            CREATE TABLE instruments (
                symbol VARCHAR PRIMARY KEY, name VARCHAR NOT NULL, type VARCHAR NOT NULL,
                exchange VARCHAR NOT NULL DEFAULT '', region VARCHAR NOT NULL DEFAULT '',
                currency VARCHAR NOT NULL DEFAULT '', price FLOAT, change_percent FLOAT,
                market_cap FLOAT, market_cap_usd FLOAT, pe_ratio FLOAT, dividend_yield FLOAT,
                avg_volume FLOAT, fundamentals_at FLOAT, identity_at FLOAT,
                is_primary BOOLEAN NOT NULL DEFAULT 1, sector VARCHAR NOT NULL DEFAULT '',
                industry VARCHAR NOT NULL DEFAULT '', profiled_at FLOAT,
                website VARCHAR NOT NULL DEFAULT '', cagr FLOAT, cagr_at FLOAT, trend VARCHAR,
                updated_at FLOAT, failed_at FLOAT
            );
            INSERT INTO instruments (symbol, name, type, trend) VALUES
                ('A', 'A', 'EQUITY', '1,2.5,1.23457'),
                ('B', 'B', 'EQUITY', ''),
                ('C', 'C', 'EQUITY', NULL);
            UPDATE alembic_version SET version_num = '0001';
            """
        )

    database = ScreenerDatabase(path)  # migrates 0001 to the latest

    with database.session() as session:
        charts = dict(session.execute(select(InstrumentTable.symbol, InstrumentTable.chart)).all())
    assert decode_chart(charts["A"]) == pytest.approx((1.0, 2.5, 1.23457), abs=1e-4)
    assert charts["B"] == b""
    assert charts["C"] is None
    with database.engine.connect() as connection:
        columns = {row[1] for row in connection.execute(text("PRAGMA table_info(instruments)"))}
    assert "trend" not in columns
