"""The ``isin_overrides`` table."""

from __future__ import annotations

from sqlalchemy import String, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column

from equicast._db.models._base import Base


class IsinOverrideTable(Base):
    """The ``isin_overrides`` table."""

    __tablename__ = "isin_overrides"
    __table_args__ = (
        UniqueConstraint("user_id", "ticker", "exchange"),
        {"sqlite_autoincrement": True},
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    user_id: Mapped[int]
    ticker: Mapped[str] = mapped_column(String(collation="NOCASE"))
    exchange: Mapped[str] = mapped_column(String(collation="NOCASE"), default="", server_default="")
    isin: Mapped[str]
