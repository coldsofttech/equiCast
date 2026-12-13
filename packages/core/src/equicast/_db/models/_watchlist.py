"""The ``watchlists`` table."""

from __future__ import annotations

from sqlalchemy import Index, String, UniqueConstraint, text
from sqlalchemy.orm import Mapped, mapped_column

from equicast._db.models._base import Base


class WatchlistTable(Base):
    """The ``watchlists`` table: a user's lists, exactly one of them the default."""

    __tablename__ = "watchlists"
    __table_args__ = (
        UniqueConstraint("user_id", "name"),
        Index("uq_watchlists_default", "user_id", unique=True, sqlite_where=text("is_default = 1")),
        {"sqlite_autoincrement": True},
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    user_id: Mapped[int]
    name: Mapped[str] = mapped_column(String(collation="NOCASE"))
    description: Mapped[str] = mapped_column(default="", server_default="")
    icon: Mapped[str | None]
    position: Mapped[int]
    is_default: Mapped[bool] = mapped_column(default=False, server_default="0")
    pinned: Mapped[bool] = mapped_column(default=False, server_default="0")
    created_at: Mapped[str]
    updated_at: Mapped[str]
