"""Writes of ticker mappings inside a caller's session."""

from __future__ import annotations

from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from collections.abc import Iterable

    from sqlalchemy.orm import Session


def _add_mappings(
    session: Session,
    user_id: int,
    source: str,
    mappings: Iterable[tuple[str, str, str, str, str]],
) -> None:
    """Add or update ``(source_ticker, isin, symbol, exchange, currency)`` mappings in a session.

    The caller commits, so the mappings can be part of a larger transaction.
    """
    from datetime import UTC, datetime

    from sqlalchemy import select

    from equicast._db.models import TickerMappingTable

    now = datetime.now(UTC).isoformat()
    for ticker, isin, symbol, exchange, currency in mappings:
        existing = session.scalar(
            select(TickerMappingTable).where(
                TickerMappingTable.user_id == user_id,
                TickerMappingTable.source == source,
                TickerMappingTable.source_ticker == ticker,
                TickerMappingTable.isin == isin,
            )
        )
        if existing is None:
            session.add(
                TickerMappingTable(
                    user_id=user_id,
                    source=source,
                    source_ticker=ticker,
                    isin=isin,
                    symbol=symbol,
                    exchange=exchange,
                    currency=currency,
                    updated_at=now,
                )
            )
        else:
            existing.symbol = symbol
            existing.exchange = exchange
            existing.currency = currency
            existing.updated_at = now
