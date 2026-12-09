"""The ``pies`` table."""

from __future__ import annotations

from sqlalchemy import String, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column

from equicast._db.models._base import Base


class PieTable(Base):
    """The ``pies`` table."""

    __tablename__ = "pies"
    __table_args__ = (
        UniqueConstraint("account_id", "name"),
        {"sqlite_autoincrement": True},
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    account_id: Mapped[int]
    name: Mapped[str] = mapped_column(String(collation="NOCASE"))
    description: Mapped[str] = mapped_column(default="", server_default="")
    icon: Mapped[str | None]
