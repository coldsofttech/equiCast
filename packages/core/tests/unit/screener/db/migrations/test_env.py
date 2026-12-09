from pathlib import Path

from sqlalchemy import text

from equicast.screener._db import _ScreenerDatabase


def test_migrations_run_on_the_connection_handed_in(tmp_path: Path) -> None:
    database = _ScreenerDatabase(tmp_path / "screener.db")

    with database.engine.connect() as connection:
        version = connection.execute(text("SELECT version_num FROM alembic_version")).scalar()

    assert version == "0001"
