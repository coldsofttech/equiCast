"""Tests for what an account's buys paid."""

from __future__ import annotations

from equicast._db import Database, HoldingRepository
from equicast._db.models import TransactionTable


def _buy(ticker: str, qty: float, price: float, currency: str | None, key: str) -> TransactionTable:
    return TransactionTable(
        user_id=1, account_id=1, ticker=ticker, trade_date="2024-01-01", side="BUY",
        quantity=qty, price=price, currency=currency, dedup_key=key,
    )  # fmt: skip


def test_bought_totals_buys_and_skips_mixed_or_missing_currency(database: Database) -> None:
    with database.session() as session, session.begin():
        session.add_all(
            [
                _buy("AAPL", 2, 10, "USD", "1"),
                _buy("aapl", 3, 20, "USD", "2"),
                _buy("VOD", 1, 100, "GBp", "3"),
                _buy("MIX", 1, 1, "USD", "4"),
                _buy("MIX", 1, 1, "EUR", "5"),
                _buy("MIX", 1, 1, "USD", "6"),
                _buy("NOC", 1, 1, None, "7"),
            ]
        )

    result = HoldingRepository(database).bought(1)

    assert result["AAPL"] == (5.0, 80.0, "USD")
    assert result["VOD"] == (1.0, 1.0, "GBP")
    assert "MIX" not in result
    assert "NOC" not in result
