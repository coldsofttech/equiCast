"""A signed-in user's holdings."""

from __future__ import annotations

from typing import TYPE_CHECKING

if TYPE_CHECKING:
    import builtins
    from collections.abc import Callable, Iterable

    from equicast._client._scope import _Scope
    from equicast._db._database import Database
    from equicast.market import PriceBar, Snapshot
    from equicast.models import Holding


class Holdings:
    """The positions the user holds in their accounts."""

    def __init__(self, database: Database, scope: _Scope) -> None:
        from equicast.holdings._store import _HoldingStore

        self._store = _HoldingStore(database)
        self._scope = scope

    def add(
        self,
        account_id: int,
        ticker: str,
        name: str = "",
        exchange: str = "",
        instrument_type: str = "",
        website: str = "",
        quantity: float = 0.0,
        average_price: float = 0.0,
    ) -> Holding:
        """Add a position to an account."""
        return self._store.add(
            self._scope.id,
            account_id,
            ticker,
            name,
            exchange,
            instrument_type,
            website,
            quantity,
            average_price,
        )

    def list(self, account_id: int) -> list[Holding]:
        """Return the positions of an account."""
        return self._store.for_account(self._scope.id, account_id)

    def bought(self, account_id: int) -> dict[str, tuple[float, float, str]]:
        """Return quantity, average price and currency bought per ticker."""
        return self._store.bought(self._scope.id, account_id)

    def refresh_delisted(
        self,
        account_id: int,
        history: Callable[[str], builtins.list[PriceBar]],
        unpriced: Iterable[str] = (),
        snapshots: Callable[[builtins.list[str]], builtins.list[Snapshot]] | None = None,
    ) -> builtins.list[str]:
        """Flag the positions the market has no usable data for; return the delisted tickers.

        ``snapshots`` prices many symbols in one request; a holding it gives a recent price for is
        cleared without downloading its history.
        """
        return self._store.refresh_delisted(
            self._scope.id, account_id, history, unpriced, snapshots
        )

    def fill_details(
        self,
        account_id: int,
        describe: Callable[[str], tuple[str, str, str, str] | None],
    ) -> int:
        """Look up the name, exchange, type and website of holdings saved without a name.

        ``describe`` returns ``(name, exchange, instrument_type, website)`` for a ticker. Return
        how many holdings were filled in.
        """
        from equicast.holdings._details import _fill_details

        return _fill_details(self._store, self._scope.id, account_id, describe)

    def delisted(
        self,
        history: Callable[[str], builtins.list[PriceBar]],
        symbols: Iterable[str],
    ) -> set[str]:
        """Return the symbols the market has no usable data for, without saving anything."""
        return self._store.delisted(history, symbols)

    def remove(self, account_id: int, ticker: str) -> None:
        """Remove a position from an account."""
        self._store.remove(self._scope.id, account_id, ticker)
