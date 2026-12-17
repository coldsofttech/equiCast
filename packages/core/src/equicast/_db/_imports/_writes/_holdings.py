"""The holdings one import writes."""

from __future__ import annotations

from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from collections.abc import Iterable, Mapping

    from sqlalchemy.orm import Session


def _save_holdings(
    session: Session,
    account_id: int,
    positions: list[tuple[str, float, float]],
    details: Mapping[str, tuple[str, str, str, str]] | None,
    currencies: Mapping[str, str] | None,
    fx_rates: Mapping[str, float] | None,
    imported_on: str,
) -> None:
    """Create or update the account's holding of each position."""
    from sqlalchemy import select

    from equicast._db.models import HoldingTable

    # One query for the account's holdings rather than one per position.
    kept = {
        row.ticker: row
        for row in session.scalars(
            select(HoldingTable).where(HoldingTable.account_id == account_id)
        )
    }
    for ticker, quantity, average_price in positions:
        holding = kept.get(ticker)
        if holding is None:
            name, exchange, instrument_type, website = (details or {}).get(ticker, ("", "", "", ""))
            holding = kept[ticker] = HoldingTable(
                account_id=account_id,
                ticker=ticker,
                name=name,
                exchange=exchange,
                instrument_type=instrument_type,
                website=website,
                quantity=quantity,
                average_price=average_price,
                currency=(currencies or {}).get(ticker, ""),
                imported_on=imported_on,
                fx_rate=(fx_rates or {}).get(ticker, 1.0),
            )
            session.add(holding)
        else:
            holding.quantity = quantity
            holding.average_price = average_price
            holding.fx_rate = (fx_rates or {}).get(ticker, holding.fx_rate)
            holding.currency = holding.currency or (currencies or {}).get(ticker, "")


def _save_pie_holdings(
    session: Session, pie_positions: Iterable[tuple[int, str, float, float]]
) -> None:
    """Create or update each pie's holding."""
    from sqlalchemy import select

    from equicast._db.models import PieHoldingTable

    positions = list(pie_positions)
    pie_ids = {pie_id for pie_id, *_ in positions}
    kept = {
        (row.pie_id, row.symbol): row
        for row in session.scalars(
            select(PieHoldingTable).where(PieHoldingTable.pie_id.in_(pie_ids))
        )
    }
    for pie_id, symbol, quantity, average_price in positions:
        in_pie = kept.get((pie_id, symbol))
        if in_pie is None:
            in_pie = kept[(pie_id, symbol)] = PieHoldingTable(
                pie_id=pie_id,
                symbol=symbol,
                target_pct=0.0,
                quantity=quantity,
                average_price=average_price,
            )
            session.add(in_pie)
        else:
            in_pie.quantity = quantity
            in_pie.average_price = average_price
