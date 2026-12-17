"""Bulk upsert in chunks, shared by the stores that replace rows with the same key."""

from __future__ import annotations

from typing import TYPE_CHECKING, Any

if TYPE_CHECKING:
    from collections.abc import Sequence

    from sqlalchemy.orm import Session

# Rows per statement, kept well under SQLite's limit on bound values (rows x columns).
_CHUNK = 500


def _upsert_chunks(
    session: Session,
    table: Any,
    rows: Sequence[dict[str, Any]],
    keys: Sequence[str],
    columns: Sequence[str],
) -> None:
    """Insert ``rows``, replacing ``columns`` of those whose ``keys`` are already stored."""
    from sqlalchemy.dialects.sqlite import insert

    for start in range(0, len(rows), _CHUNK):
        statement = insert(table).values(rows[start : start + _CHUNK])
        update = {column: statement.excluded[column] for column in columns}
        session.execute(statement.on_conflict_do_update(index_elements=list(keys), set_=update))
