"""The ``password_history`` table."""

from typing import ClassVar

from sqlalchemy import LargeBinary
from sqlalchemy.orm import Mapped, mapped_column

from equicast.db.models.base import Base


class PasswordHistoryTable(Base):
    """The ``password_history`` table: earlier passwords of a user, kept as salted hashes."""

    __tablename__ = "password_history"
    __table_args__: ClassVar[dict[str, bool]] = {"sqlite_autoincrement": True}

    id: Mapped[int] = mapped_column(primary_key=True)
    user_id: Mapped[int]
    salt: Mapped[bytes] = mapped_column(LargeBinary)
    password_hash: Mapped[bytes] = mapped_column(LargeBinary)
