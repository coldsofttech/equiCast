"""Moving to the info tables drops the icons the general cache used to hold."""

from pathlib import Path

from alembic import command
from alembic.config import Config
from sqlalchemy import create_engine, text

import equicast.market._db as market_db
from equicast.market._db import _MarketDatabase


def _upgrade(engine, revision: str) -> None:
    config = Config()
    config.set_main_option("script_location", str(Path(market_db.__file__).parent / "_migrations"))
    with engine.begin() as connection:
        config.attributes["connection"] = connection
        command.upgrade(config, revision)


def test_old_icon_rows_are_dropped_and_other_answers_stay(tmp_path: Path) -> None:
    engine = create_engine(f"sqlite:///{tmp_path / 'market.db'}")
    _upgrade(engine, "0003")
    with engine.begin() as connection:
        for key in ("(13, 'icon', 'https://a.com')", "(13, 'search', 'apple')"):
            connection.execute(
                text("INSERT INTO cache (key, value) VALUES (:key, :value)"),
                {"key": key, "value": b"x"},
            )
    _upgrade(engine, "head")
    with engine.connect() as connection:
        kept = connection.execute(text("SELECT key FROM cache")).scalars().all()
    assert kept == ["(13, 'search', 'apple')"]


def test_the_three_tables_exist(tmp_path: Path) -> None:
    database = _MarketDatabase(tmp_path / "market.db")
    with database.engine.connect() as connection:
        names = set(
            connection.execute(text("SELECT name FROM sqlite_master WHERE type='table'"))
            .scalars()
            .all()
        )
    assert {"cache_instruments", "cache_profiles", "cache_icons"} <= names
