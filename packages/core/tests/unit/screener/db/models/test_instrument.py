from pathlib import Path
from typing import cast

import pytest
from sqlalchemy import Table

from equicast.screener._db._models import _Base, _InstrumentTable


def _table(model: type[_Base]) -> Table:
    return cast("Table", model.__table__)


def test_instrument_primary_key_is_the_symbol() -> None:
    table = _table(_InstrumentTable)

    assert [column.name for column in table.primary_key.columns] == ["symbol"]


def test_instrument_required_columns() -> None:
    table = _InstrumentTable.__table__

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
    assert _InstrumentTable.__table__.c[column].nullable


def test_instrument_indexes() -> None:
    indexes = {i.name: [c.name for c in i.columns] for i in _table(_InstrumentTable).indexes}

    assert indexes == {
        "instruments_type_cap": ["type", "market_cap_usd"],
        "instruments_region": ["type", "region"],
    }


def test_instrument_defaults_are_filled_by_the_database(tmp_path: Path) -> None:
    from equicast.screener._db import _ScreenerDatabase

    database = _ScreenerDatabase(tmp_path / "screener.db")
    with database.session() as session:
        session.add(_InstrumentTable(symbol="AAPL", name="Apple", type="EQUITY"))
        session.commit()
        row = session.get(_InstrumentTable, "AAPL")

        assert row is not None
        assert (row.exchange, row.region, row.currency, row.sector) == ("", "", "", "")
        assert row.is_primary is True
        assert row.price is None
