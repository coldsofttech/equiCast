from sqlalchemy.orm import DeclarativeBase

from equicast_screener._db._models import _Base


def test_base_is_a_declarative_base() -> None:
    assert issubclass(_Base, DeclarativeBase)


def test_base_knows_both_tables() -> None:
    assert set(_Base.metadata.tables) == {"instruments", "meta"}
