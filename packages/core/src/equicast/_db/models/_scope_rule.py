"""The ``scope_rules`` table."""

from __future__ import annotations

from sqlalchemy import JSON, Index
from sqlalchemy.orm import Mapped, mapped_column

from equicast._db.models._base import Base


class ScopeRuleTable(Base):
    """The ``scope_rules`` table: one include rule of a user's Screener scope."""

    __tablename__ = "scope_rules"
    __table_args__ = (Index("ix_scope_rules_user_id", "user_id"), {"sqlite_autoincrement": True})

    id: Mapped[int] = mapped_column(primary_key=True)
    user_id: Mapped[int]
    field: Mapped[str]
    values: Mapped[list[str]] = mapped_column(JSON)
