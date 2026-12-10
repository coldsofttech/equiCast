"""The ``goals`` table."""

from __future__ import annotations

from sqlalchemy.orm import Mapped, mapped_column

from equicast._db.models._base import Base


class GoalTable(Base):
    """The ``goals`` table: the targets a user is saving towards."""

    __tablename__ = "goals"
    __table_args__ = ({"sqlite_autoincrement": True},)

    id: Mapped[int] = mapped_column(primary_key=True)
    user_id: Mapped[int]
    name: Mapped[str]
    purpose: Mapped[str]
    custom_purpose: Mapped[str] = mapped_column(default="", server_default="")
    description: Mapped[str] = mapped_column(default="", server_default="")
    icon: Mapped[str | None]
    target_amount: Mapped[float]
    target_date: Mapped[str | None]
    status: Mapped[str] = mapped_column(default="active", server_default="active")
    achieved_at: Mapped[str | None]
    held_open: Mapped[bool] = mapped_column(default=False, server_default="0")
    position: Mapped[int]
    created_at: Mapped[str]
    updated_at: Mapped[str]
