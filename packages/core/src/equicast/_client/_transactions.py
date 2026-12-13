"""A signed-in user's transactions."""

from __future__ import annotations

from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from equicast._client._scope import _Scope
    from equicast._db._database import Database
    from equicast.models import TransactionPage


class Transactions:
    """The buys and sells recorded for the user's holdings."""

    def __init__(self, database: Database, scope: _Scope) -> None:
        from equicast.transactions._store import _TransactionStore

        self._store = _TransactionStore(database)
        self._scope = scope

    def for_holding(
        self,
        account_id: int,
        ticker: str,
        page: int = 1,
        size: int = 5,
        side: str | None = None,
        sort: str = "date",
        ascending: bool = False,
    ) -> TransactionPage:
        """Return one page of a holding's transactions."""
        return self._store.for_holding(
            self._scope.id, account_id, ticker, page, size, side, sort, ascending
        )

    def for_scope(
        self,
        account_id: int,
        pie_id: int | None = None,
        page: int = 1,
        size: int = 5,
        side: str | None = None,
        sort: str = "date",
        ascending: bool = False,
    ) -> TransactionPage:
        """Return one page of an account's (or a pie's) transactions."""
        return self._store.for_scope(
            self._scope.id, account_id, pie_id, page, size, side, sort, ascending
        )

    def add(
        self,
        account_id: int,
        ticker: str,
        trade_date: str,
        side: str,
        quantity: float,
        price: float,
        fx_rate: float | None = None,
        pie_id: int = 0,
        currency: str | None = None,
    ) -> int:
        """Record a transaction priced in the listing's ``currency`` and return its id."""
        return self._store.add(
            self._scope.id,
            account_id,
            ticker,
            trade_date,
            side,
            quantity,
            price,
            fx_rate,
            pie_id,
            currency,
        )

    def update(
        self,
        account_id: int,
        ticker: str,
        trade_id: int,
        trade_date: str,
        side: str,
        quantity: float,
        price: float,
        fx_rate: float | None = None,
        currency: str | None = None,
        pie_id: int | None = None,
    ) -> None:
        """Change a transaction; ``pie_id`` moves it to a pie, or to the account when 0."""
        self._store.update(
            self._scope.id,
            account_id,
            ticker,
            trade_id,
            trade_date,
            side,
            quantity,
            price,
            fx_rate,
            currency,
            pie_id,
        )

    def delete(self, account_id: int, ticker: str, trade_id: int) -> None:
        """Delete a transaction."""
        self._store.delete(self._scope.id, account_id, ticker, trade_id)
