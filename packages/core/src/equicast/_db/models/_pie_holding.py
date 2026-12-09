"""The ``pie_holdings`` table."""

from __future__ import annotations

from sqlalchemy import CheckConstraint, String, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column

from equicast._db.models._base import Base


class PieHoldingTable(Base):
    """The ``pie_holdings`` table."""

    __tablename__ = "pie_holdings"
    __table_args__ = (
        UniqueConstraint("pie_id", "symbol"),
        CheckConstraint("target_pct >= 0 AND target_pct <= 100"),
        {"sqlite_autoincrement": True},
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    pie_id: Mapped[int]
    symbol: Mapped[str] = mapped_column(String(collation="NOCASE"))
    quantity: Mapped[float] = mapped_column(default=0.0, server_default="0")
    average_price: Mapped[float] = mapped_column(default=0.0, server_default="0")
    target_pct: Mapped[float]
