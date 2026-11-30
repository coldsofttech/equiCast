"""The tables, declared once; Alembic migrations are written against these."""

from equicast_screener.db.models.base import Base
from equicast_screener.db.models.instrument import InstrumentTable
from equicast_screener.db.models.meta import MetaTable

__all__ = ["Base", "InstrumentTable", "MetaTable"]
