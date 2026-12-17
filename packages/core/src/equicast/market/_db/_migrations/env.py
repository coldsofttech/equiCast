"""Alembic environment: runs migrations on the connection :class:`_MarketDatabase` hands in."""

from alembic import context

from equicast.market._db._models import _Base

connection = context.config.attributes["connection"]
context.configure(connection=connection, target_metadata=_Base.metadata, render_as_batch=True)
with context.begin_transaction():
    context.run_migrations()
