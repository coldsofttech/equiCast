"""Reads and writes of the ``isin_overrides`` table."""

from sqlalchemy import select

from equicast.db.database import Database
from equicast.db.models import IsinOverrideTable


class IsinOverrideRepository:
    """Store and look up the ISINs a user entered by hand."""

    def __init__(self, database: Database) -> None:
        self._database = database

    def get(self, user_id: int, ticker: str, exchange: str) -> str | None:
        """Return the ISIN a user set for a ticker on an exchange, or ``None``."""
        with self._database.session() as session:
            return session.scalar(
                select(IsinOverrideTable.isin).where(
                    IsinOverrideTable.user_id == user_id,
                    IsinOverrideTable.ticker == ticker,
                    IsinOverrideTable.exchange == exchange,
                )
            )

    def set(self, user_id: int, ticker: str, exchange: str, isin: str) -> None:
        """Store an ISIN for a ticker on an exchange, replacing any earlier one."""
        with self._database.session() as session:
            override = session.scalar(
                select(IsinOverrideTable).where(
                    IsinOverrideTable.user_id == user_id,
                    IsinOverrideTable.ticker == ticker,
                    IsinOverrideTable.exchange == exchange,
                )
            )
            if override is None:
                session.add(
                    IsinOverrideTable(user_id=user_id, ticker=ticker, exchange=exchange, isin=isin)
                )
            else:
                override.isin = isin
            session.commit()

    def delete(self, user_id: int, ticker: str, exchange: str) -> bool:
        """Remove an override; return whether there was one."""
        with self._database.session() as session:
            override = session.scalar(
                select(IsinOverrideTable).where(
                    IsinOverrideTable.user_id == user_id,
                    IsinOverrideTable.ticker == ticker,
                    IsinOverrideTable.exchange == exchange,
                )
            )
            if override is None:
                return False
            session.delete(override)
            session.commit()
            return True
