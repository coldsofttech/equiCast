"""The ``meta`` table."""

from sqlalchemy.orm import Mapped, mapped_column

from equicast_screener.db.models.base import Base


class MetaTable(Base):
    """The ``meta`` table: the Screener's settings and refresh timestamps."""

    __tablename__ = "meta"

    key: Mapped[str] = mapped_column(primary_key=True)
    value: Mapped[str]
