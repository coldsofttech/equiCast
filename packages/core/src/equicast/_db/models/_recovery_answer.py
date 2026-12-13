"""The ``recovery_answers`` table."""

from __future__ import annotations

from sqlalchemy import LargeBinary
from sqlalchemy.orm import Mapped, mapped_column

from equicast._db.models._base import Base


class RecoveryAnswerTable(Base):
    """The ``recovery_answers`` table: one security answer of a user, salted and hashed."""

    __tablename__ = "recovery_answers"
    __table_args__ = ({"sqlite_autoincrement": True},)

    id: Mapped[int] = mapped_column(primary_key=True)
    user_id: Mapped[int]
    question_set: Mapped[int]
    question: Mapped[int]
    salt: Mapped[bytes] = mapped_column(LargeBinary)
    answer_hash: Mapped[bytes] = mapped_column(LargeBinary)
