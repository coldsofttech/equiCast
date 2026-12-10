"""The ``watchlist_items`` table."""

from __future__ import annotations

from sqlalchemy import String, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column

from equicast._db.models._base import Base


class WatchlistItemTable(Base):
    """The ``watchlist_items`` table: the symbols in a watchlist."""

    __tablename__ = "watchlist_items"
    __table_args__ = (
        UniqueConstraint("watchlist_id", "symbol"),
        {"sqlite_autoincrement": True},
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    watchlist_id: Mapped[int]
    symbol: Mapped[str] = mapped_column(String(collation="NOCASE"))
    position: Mapped[int]
    note: Mapped[str] = mapped_column(default="", server_default="")
    added_at: Mapped[str]
    added_price: Mapped[float | None]
    added_currency: Mapped[str | None]
