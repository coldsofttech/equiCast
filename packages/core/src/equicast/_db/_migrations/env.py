"""Alembic environment: runs migrations on the connection :class:`Database` hands in."""

from alembic import context

from equicast._db import models

# Load every table so ``Base.metadata`` is complete; the models package loads them on demand.
for _name in models.__all__:
    getattr(models, _name)

connection = context.config.attributes["connection"]
context.configure(connection=connection, target_metadata=models.Base.metadata, render_as_batch=True)
with context.begin_transaction():
    context.run_migrations()
