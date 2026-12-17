"""A new market database has every table, made by the one initial migration."""

from pathlib import Path

from sqlalchemy import text

from equicast.market._db import _MarketDatabase


def test_the_initial_migration_creates_every_table(tmp_path: Path) -> None:
    database = _MarketDatabase(tmp_path / "market.db")
    with database.engine.connect() as connection:
        names = set(
            connection.execute(text("SELECT name FROM sqlite_master WHERE type='table'"))
            .scalars()
            .all()
        )
    assert {
        "meta",
        "price_latest",
        "bars_daily",
        "bars_intraday",
        "documents",
        "sync_state",
        "fund_holdings",
        "cache",
        "cache_instruments",
        "cache_profiles",
        "cache_icons",
    } <= names
