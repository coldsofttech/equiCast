"""Alembic environment: runs migrations on the connection :class:`_MarketDatabase` hands in."""

from equicast._db._alembic_env import _run_migrations
from equicast.market._db._models import _Base

_run_migrations(_Base.metadata)
