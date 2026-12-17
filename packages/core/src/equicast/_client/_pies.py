"""A signed-in user's pies."""

from __future__ import annotations

from typing import TYPE_CHECKING

if TYPE_CHECKING:
    import builtins
    from collections.abc import Callable, Iterable

    from equicast._client._scope import _Scope
    from equicast._db._database import Database
    from equicast.models import Pie, PieHolding

    _PriceOf = Callable[[str], float | None]


class Pies:
    """Group holdings of an account into pies with target weights."""

    def __init__(self, database: Database, scope: _Scope) -> None:
        from equicast.pies._store._store import _PieStore

        self._store = _PieStore(database)
        self._scope = scope

    def add(
        self, account_id: int, name: str, description: str = "", icon: str | None = None
    ) -> Pie:
        """Create a pie."""
        return self._store.add(self._scope.id, account_id, name, description, icon)

    def list(self, account_id: int) -> list[Pie]:
        """Return the pies of an account."""
        return self._store.for_account(self._scope.id, account_id)

    def get(self, account_id: int, pie_id: int) -> Pie:
        """Return one pie."""
        return self._store.get(self._scope.id, account_id, pie_id)

    def update(
        self,
        account_id: int,
        pie_id: int,
        name: str,
        description: str = "",
        icon: str | None = None,
    ) -> Pie:
        """Change a pie."""
        return self._store.update(self._scope.id, account_id, pie_id, name, description, icon)

    def delete(self, account_id: int, pie_id: int) -> None:
        """Delete a pie."""
        self._store.delete(self._scope.id, account_id, pie_id)

    def holdings(
        self, account_id: int, pie_id: int, price_of: _PriceOf | None = None
    ) -> builtins.list[PieHolding]:
        """Return what a pie holds."""
        return self._store.holdings(self._scope.id, account_id, pie_id, price_of)

    def holdings_by_pie(
        self, account_id: int, price_of: _PriceOf | None = None
    ) -> dict[int, builtins.list[PieHolding]]:
        """Return what every pie of an account holds, by pie id, without a query per pie."""
        return self._store.holdings_by_pie(self._scope.id, account_id, price_of)

    def replace_holdings(
        self,
        account_id: int,
        pie_id: int,
        allocations: Iterable[tuple[str, float]],
        price_of: _PriceOf | None = None,
    ) -> builtins.list[PieHolding]:
        """Replace what a pie holds with the given ``(symbol, percent)`` pairs."""
        return self._store.replace_holdings(
            self._scope.id, account_id, pie_id, allocations, price_of
        )

    def import_holding(
        self,
        account_id: int,
        pie_id: int,
        symbol: str,
        percent: float,
        price_of: _PriceOf | None = None,
    ) -> builtins.list[PieHolding]:
        """Move part of an account holding into a pie."""
        return self._store.import_holding(
            self._scope.id, account_id, pie_id, symbol, percent, price_of
        )

    def export_holding(
        self,
        account_id: int,
        pie_id: int,
        symbol: str,
        percent: float,
        price_of: _PriceOf | None = None,
    ) -> builtins.list[PieHolding]:
        """Move part of a pie holding back to the account."""
        return self._store.export_holding(
            self._scope.id, account_id, pie_id, symbol, percent, price_of
        )
