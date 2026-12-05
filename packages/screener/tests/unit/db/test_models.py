from pathlib import Path
from typing import cast

import pytest
from sqlalchemy import Table, inspect
from sqlalchemy.orm import DeclarativeBase

from equicast_screener.db import models
from equicast_screener.db.models import Base, InstrumentTable, MetaTable


def _table(model: type[Base]) -> Table:
    return cast("Table", model.__table__)


def test_package_exports_the_tables() -> None:
    assert models.__all__ == ["Base", "InstrumentTable", "MetaTable"]


def test_base_is_a_declarative_base() -> None:
    assert issubclass(Base, DeclarativeBase)


def test_base_knows_both_tables() -> None:
    assert set(Base.metadata.tables) == {"instruments", "meta"}


def test_meta_table_columns() -> None:
    table = _table(MetaTable)

    assert [column.name for column in table.primary_key.columns] == ["key"]
    assert not table.c.value.nullable


def test_instrument_primary_key_is_the_symbol() -> None:
    table = _table(InstrumentTable)

    assert [column.name for column in table.primary_key.columns] == ["symbol"]


def test_instrument_required_columns() -> None:
    table = InstrumentTable.__table__

    assert {c.name for c in table.columns if not c.nullable} == {
        "symbol",
        "name",
        "type",
        "exchange",
        "region",
        "currency",
        "is_primary",
        "sector",
        "industry",
        "website",
        "fund_family",
        "fund_category",
    }


@pytest.mark.parametrize(
    "column",
    [
        "price",
        "change_percent",
        "market_cap",
        "market_cap_usd",
        "pe_ratio",
        "dividend_yield",
        "avg_volume",
        "fundamentals_at",
        "identity_at",
        "profiled_at",
        "cagr",
        "cagr_at",
        "chart",
        "updated_at",
        "failed_at",
    ],
)
def test_instrument_figures_are_optional(column: str) -> None:
    assert InstrumentTable.__table__.c[column].nullable


def test_instrument_indexes() -> None:
    indexes = {i.name: [c.name for c in i.columns] for i in _table(InstrumentTable).indexes}

    assert indexes == {
        "instruments_type_cap": ["type", "market_cap_usd"],
        "instruments_region": ["type", "region"],
    }


def test_instrument_defaults_are_filled_by_the_database(tmp_path: Path) -> None:
    from equicast_screener.db import ScreenerDatabase

    database = ScreenerDatabase(tmp_path / "screener.db")
    with database.session() as session:
        session.add(InstrumentTable(symbol="AAPL", name="Apple", type="EQUITY"))
        session.commit()
        row = session.get(InstrumentTable, "AAPL")

        assert row is not None
        assert (row.exchange, row.region, row.currency, row.sector) == ("", "", "", "")
        assert row.is_primary is True
        assert row.price is None


def test_tables_match_the_migration(tmp_path: Path) -> None:
    from equicast_screener.db import ScreenerDatabase

    database = ScreenerDatabase(tmp_path / "screener.db")
    inspector = inspect(database.engine)

    for table in Base.metadata.tables.values():
        migrated = {c["name"] for c in inspector.get_columns(table.name)}
        assert migrated == {c.name for c in table.columns}
