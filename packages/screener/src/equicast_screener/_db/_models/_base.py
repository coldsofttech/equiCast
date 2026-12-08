"""The declarative base shared by every table."""

from sqlalchemy.orm import DeclarativeBase


class _Base(DeclarativeBase):
    """Base of every table class."""
