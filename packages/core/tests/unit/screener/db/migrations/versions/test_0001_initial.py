from pathlib import Path

from alembic import command
from alembic.config import Config
from sqlalchemy import create_engine, inspect

from equicast.screener._db import _database, _ScreenerDatabase
from equicast.screener._db._models import _Base


def test_tables_match_the_migration(tmp_path: Path) -> None:

    database = _ScreenerDatabase(tmp_path / "screener.db")
    inspector = inspect(database.engine)

    for table in _Base.metadata.tables.values():
        migrated = {c["name"] for c in inspector.get_columns(table.name)}
        assert migrated == {c.name for c in table.columns}


def test_downgrade_drops_both_tables_and_upgrade_brings_them_back(tmp_path: Path) -> None:
    engine = create_engine(f"sqlite:///{tmp_path / 'screener.db'}")
    config = Config()
    config.set_main_option("script_location", str(Path(_database.__file__).parent / "_migrations"))

    with engine.begin() as connection:
        config.attributes["connection"] = connection
        command.upgrade(config, "head")
        command.downgrade(config, "base")
        assert set(inspect(connection).get_table_names()) == {"alembic_version"}
        command.upgrade(config, "head")
        assert {"instruments", "meta"} <= set(inspect(connection).get_table_names())
    engine.dispose()
