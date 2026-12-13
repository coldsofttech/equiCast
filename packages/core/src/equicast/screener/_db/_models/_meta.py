"""The ``meta`` table."""

from sqlalchemy.orm import Mapped, mapped_column

from equicast.screener._db._models._base import _Base


class _MetaTable(_Base):
    """The ``meta`` table: the Screener's settings and refresh timestamps."""

    __tablename__ = "meta"

    key: Mapped[str] = mapped_column(primary_key=True)
    value: Mapped[str]
