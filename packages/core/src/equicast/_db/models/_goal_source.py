"""The ``goal_sources`` table."""

from __future__ import annotations

from sqlalchemy import CheckConstraint, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column

from equicast._db.models._base import Base


class GoalSourceTable(Base):
    """The ``goal_sources`` table: the account or pie share that funds a goal."""

    __tablename__ = "goal_sources"
    __table_args__ = (
        UniqueConstraint("goal_id", "account_id"),
        UniqueConstraint("goal_id", "pie_id"),
        CheckConstraint("(account_id IS NULL) != (pie_id IS NULL)"),
        {"sqlite_autoincrement": True},
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    goal_id: Mapped[int]
    account_id: Mapped[int | None]
    pie_id: Mapped[int | None]
    share_type: Mapped[str]
    share_value: Mapped[float]
