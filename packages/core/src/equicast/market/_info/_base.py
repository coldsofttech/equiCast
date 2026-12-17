"""Reading and writing one kind of kept answer in the market database."""

from __future__ import annotations

from typing import TYPE_CHECKING, Any

if TYPE_CHECKING:
    from collections.abc import Callable

    from equicast.market._db import _MarketDatabase
    from equicast.market._settings import CacheTtls


class _Kept:
    """One table of answers, each kept until its ``expires_at`` (Unix seconds).

    A table that cannot be read or written never breaks a lookup: it answers as if it were empty.
    """

    def __init__(self, database: _MarketDatabase, ttls: CacheTtls) -> None:
        self._database = database
        self._ttls = ttls

    def _read(self, model: Any, key: str, convert: Callable[[Any], Any]) -> tuple[Any, bool] | None:
        """Return ``(answer, still_fresh)`` for ``key``, or ``None`` if nothing is kept."""
        import time

        def read() -> tuple[Any, bool] | None:
            with self._database.session() as session:
                row = session.get(model, key)
                if row is None:
                    return None
                answer: Any = convert(row)
                return answer, bool(row.expires_at > time.time())

        result: tuple[Any, bool] | None = self._guarded(read)
        return result

    def _write(self, row: Any) -> None:
        """Keep a row, replacing the one with the same key."""

        def write() -> None:
            with self._database.session() as session:
                session.merge(row)

        self._guarded(write)

    def _wipe(self, model: Any) -> None:
        """Forget every answer of a table."""
        from sqlalchemy import delete

        with self._database.session() as session:
            session.execute(delete(model))

    def _guarded(self, action: Callable[[], Any]) -> Any:
        """Run a database step; if the file was deleted, recreate it and answer as if empty."""
        from contextlib import suppress

        from sqlalchemy.exc import SQLAlchemyError

        try:
            return action()
        except SQLAlchemyError:
            with suppress(SQLAlchemyError):
                self._database.ensure()
            return None


def _symbol(symbol: str) -> str:
    """Return the key a symbol is kept under."""
    return symbol.strip().upper()
