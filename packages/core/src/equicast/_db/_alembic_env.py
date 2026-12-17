"""Alembic environment shared by the SQLite files: runs migrations on the connection handed in."""

from __future__ import annotations

from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from sqlalchemy import MetaData


def _run_migrations(metadata: MetaData) -> None:
    """Run the pending migrations on the connection the database object passed to Alembic."""
    from alembic import context

    connection = context.config.attributes["connection"]
    context.configure(connection=connection, target_metadata=metadata, render_as_batch=True)
    with context.begin_transaction():
        context.run_migrations()
