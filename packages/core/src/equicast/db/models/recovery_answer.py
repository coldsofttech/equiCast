"""The ``recovery_answers`` table."""

from typing import ClassVar

from sqlalchemy import LargeBinary
from sqlalchemy.orm import Mapped, mapped_column

from equicast.db.models.base import Base


class RecoveryAnswerTable(Base):
    """The ``recovery_answers`` table: a user's answer to one security question, as a salted hash."""

    __tablename__ = "recovery_answers"
    __table_args__: ClassVar[dict[str, bool]] = {"sqlite_autoincrement": True}

    id: Mapped[int] = mapped_column(primary_key=True)
    user_id: Mapped[int]
    question_set: Mapped[int]
    question: Mapped[int]
    salt: Mapped[bytes] = mapped_column(LargeBinary)
    answer_hash: Mapped[bytes] = mapped_column(LargeBinary)
