"""The rows one import writes, each added to the caller's open session."""

from __future__ import annotations

from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from collections.abc import Iterable, Mapping
    from typing import Any

    from sqlalchemy.orm import Session

    from equicast.imports import TradePlan


def _pie_prefix(pie_id: int) -> str:
    """Return what a pie's ledger keys start with; the account's keys have no prefix."""
    return f"pie{pie_id}:" if pie_id else ""


def _record_batch(
    session: Session,
    user_id: int,
    account_id: int,
    source: str,
    file_hash: str,
    row_count: int,
    file_tickers: Iterable[str],
) -> Any:
    """Record the file and the tickers taken from it, refusing ones taken before."""
    from datetime import UTC, datetime

    from sqlalchemy import select
    from sqlalchemy.exc import IntegrityError

    from equicast._db.models import ImportBatchTable, ImportBatchTickerTable
    from equicast.errors import DuplicateImportError

    batch = session.scalar(
        select(ImportBatchTable).where(
            ImportBatchTable.account_id == account_id,
            ImportBatchTable.source == source,
            ImportBatchTable.file_hash == file_hash,
        )
    )
    if batch is None:
        batch = ImportBatchTable(
            user_id=user_id,
            account_id=account_id,
            source=source,
            file_hash=file_hash,
            row_count=row_count,
            created_at=datetime.now(UTC).isoformat(),
        )
        session.add(batch)
    else:
        batch.row_count += row_count
    try:
        session.flush()
        for ticker in dict.fromkeys(t.upper() for t in file_tickers):
            session.add(ImportBatchTickerTable(batch_id=batch.id, ticker=ticker))
        session.flush()
    except IntegrityError:
        raise DuplicateImportError("this file was already imported") from None
    return batch


def _record_run(
    session: Session,
    user_id: int,
    account_id: int,
    batch_id: int,
    source: str,
    positions: list[tuple[str, float, float]],
    plans: Mapping[int, TradePlan],
) -> Any:
    """Record this confirmed import and the positions it set."""
    from datetime import UTC, datetime

    from equicast._db.models import ImportRunHoldingTable, ImportRunTable
    from equicast.imports import cost_price

    planned_trades = [trade for plan in plans.values() for trade in plan.trades]
    run = ImportRunTable(
        user_id=user_id,
        account_id=account_id,
        batch_id=batch_id,
        source=source,
        created_at=datetime.now(UTC).isoformat(),
        holdings_count=len(positions),
        trades_count=len(planned_trades),
        total_value=round(
            sum(t.no_of_shares * cost_price(t) for t in planned_trades)
            if planned_trades
            else sum(quantity * price for _, quantity, price in positions),
            2,
        ),
    )
    session.add(run)
    session.flush()
    for ticker, quantity, average_price in positions:
        session.add(
            ImportRunHoldingTable(
                run_id=run.id, ticker=ticker, quantity=quantity, average_price=average_price
            )
        )
    return run


def _save_ledger(
    session: Session,
    user_id: int,
    account_id: int,
    batch_id: int,
    run_id: int,
    plans: Mapping[int, TradePlan],
) -> None:
    """Add each plan's opening balances and trades to the ledger."""
    from equicast._db.models import TransactionTable
    from equicast.imports import OPENING_DATE, cost_price
    from equicast.imports._types import _OPENING_KEY

    for pie_id, plan in plans.items():
        prefix = _pie_prefix(pie_id)
        for ticker, quantity, average_price in plan.openings:
            session.add(
                TransactionTable(
                    user_id=user_id,
                    account_id=account_id,
                    batch_id=None,
                    pie_id=pie_id,
                    ticker=ticker,
                    trade_date=OPENING_DATE,
                    side="BUY",
                    quantity=quantity,
                    price=average_price,
                    cost_price=average_price,
                    dedup_key=prefix + _OPENING_KEY,
                )
            )
        for trade in plan.trades:
            session.add(
                TransactionTable(
                    user_id=user_id,
                    account_id=account_id,
                    batch_id=batch_id,
                    run_id=run_id,
                    pie_id=pie_id,
                    ticker=trade.ticker.upper(),
                    trade_date=trade.trade_date,
                    side=trade.side,
                    quantity=trade.no_of_shares,
                    price=trade.price,
                    currency=trade.currency,
                    fx_rate=trade.fx_rate,
                    fx_rate_date=trade.fx_rate_date,
                    sdrt=trade.sdrt,
                    fx_fee=trade.fx_fee,
                    cost_price=cost_price(trade),
                    dedup_key=prefix + trade.dedup_key,
                )
            )
