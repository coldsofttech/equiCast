"""Shifting a share of a holding's trades between the account and a pie."""

from __future__ import annotations

from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from sqlalchemy.orm import Session

    from equicast._db._transactions._ledger._ledger import _TransactionLedger

_WHOLE = 1 - 1e-9


def _shift_trades(
    ledger: _TransactionLedger,
    session: Session,
    account_id: int,
    ticker: str,
    pie_id: int,
    into_pie: bool,
    fraction: float,
) -> bool:
    """Move ``fraction`` of every live trade of ``ticker`` between the account and a pie.

    A whole trade moves with its date, price and FX rate; a partial move splits each trade in
    proportion, so every row stays a real trade. Positions that only had a quantity are first
    recorded as trades. Call it before the holdings change. Returns whether any trade was found;
    the caller then rebuilds both holdings from their trades.
    """
    import uuid

    from sqlalchemy import select

    from equicast._db.models import TransactionTable

    source, target = (0, pie_id) if into_pie else (pie_id, 0)
    ledger._keep_opening(session, account_id, ticker, source)
    ledger._keep_opening(session, account_id, ticker, target)
    trades = list(
        session.scalars(
            select(TransactionTable)
            .where(
                TransactionTable.account_id == account_id,
                TransactionTable.ticker == ticker,
                TransactionTable.pie_id == source,
                TransactionTable.deleted_at.is_(None),
            )
            .order_by(TransactionTable.trade_date, TransactionTable.id)
        )
    )
    prefix = f"pie{target}:" if target else ""
    for trade in trades:
        if fraction >= _WHOLE:
            ledger._move(session, trade, target)
            continue
        part = round(trade.quantity * fraction, 8)
        if part <= 0:
            continue
        share = part / trade.quantity
        session.add(
            TransactionTable(
                user_id=trade.user_id,
                account_id=account_id,
                batch_id=trade.batch_id,
                run_id=trade.run_id,
                pie_id=target,
                ticker=ticker,
                trade_date=trade.trade_date,
                side=trade.side,
                quantity=part,
                price=trade.price,
                currency=trade.currency,
                fx_rate=trade.fx_rate,
                fx_rate_date=trade.fx_rate_date,
                sdrt=None if trade.sdrt is None else trade.sdrt * share,
                fx_fee=None if trade.fx_fee is None else trade.fx_fee * share,
                cost_price=trade.cost_price,
                dedup_key=f"{prefix}manual:{uuid.uuid4().hex}",
            )
        )
        trade.quantity = round(trade.quantity - part, 8)
        trade.sdrt = None if trade.sdrt is None else trade.sdrt * (1 - share)
        trade.fx_fee = None if trade.fx_fee is None else trade.fx_fee * (1 - share)
    session.flush()
    return bool(trades)
