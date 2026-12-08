from typing import cast

from sqlalchemy import Table

from equicast_screener._db._models import _Base, _MetaTable


def _table(model: type[_Base]) -> Table:
    return cast("Table", model.__table__)


def test_meta_table_columns() -> None:
    table = _table(_MetaTable)

    assert [column.name for column in table.primary_key.columns] == ["key"]
    assert not table.c.value.nullable
