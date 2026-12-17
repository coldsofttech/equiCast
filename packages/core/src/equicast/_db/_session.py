"""A session that is one transaction: committed when its ``with`` block ends cleanly.

Imported only when a session is opened, so SQLAlchemy loads on first use.
"""

from __future__ import annotations

from typing import TYPE_CHECKING

from sqlalchemy.orm import Session

if TYPE_CHECKING:
    from types import TracebackType

    from sqlalchemy import Engine


class _TransactionSession(Session):
    """Commit when the ``with`` block ends, roll back if it raised, and always close."""

    def __exit__(
        self,
        exc_type: type[BaseException] | None,
        exc: BaseException | None,
        tb: TracebackType | None,
    ) -> None:
        try:
            if exc_type is None:
                self.commit()
            else:
                self.rollback()
        finally:
            self.close()


def _open_session(engine: Engine) -> Session:
    """Return a session for ``engine`` that commits on a clean exit and rolls back on an error."""
    return _TransactionSession(engine, expire_on_commit=False)
