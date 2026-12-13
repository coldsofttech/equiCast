"""A signed-in user's watchlists."""

from __future__ import annotations

from typing import TYPE_CHECKING

if TYPE_CHECKING:
    import builtins
    from collections.abc import Callable, Iterable

    from equicast._client._scope import _Scope
    from equicast._db._database import Database
    from equicast.models import Watchlist, WatchlistItem
    from equicast.watchlists._held import HeldInstrument

    _AddedPrice = Callable[[str], tuple[float, str] | None]


class Watchlists:
    """Follow instruments in lists, without holding them."""

    def __init__(self, database: Database, scope: _Scope) -> None:
        from equicast.watchlists._store._store import _WatchlistStore

        self._database = database
        self._store = _WatchlistStore(database)
        self._scope = scope

    def list(self) -> builtins.list[Watchlist]:
        """Return the watchlists in order, creating the default one on first use."""
        return self._store._all(self._scope.id)

    def get(self, watchlist_id: int) -> Watchlist:
        """Return one watchlist."""
        return self._store._get(self._scope.id, watchlist_id)

    def add(self, name: str, description: str = "", icon: str | None = None) -> Watchlist:
        """Create a watchlist."""
        return self._store._create(self._scope.id, name, description, icon)

    def update(
        self, watchlist_id: int, name: str, description: str = "", icon: str | None = None
    ) -> Watchlist:
        """Change a watchlist."""
        return self._store._change(self._scope.id, watchlist_id, name, description, icon)

    def delete(self, watchlist_id: int) -> None:
        """Delete a watchlist and its items."""
        self._store._remove(self._scope.id, watchlist_id)

    def reorder(self, watchlist_ids: builtins.list[int]) -> builtins.list[Watchlist]:
        """Place the watchlists in the order given."""
        return self._store._order(self._scope.id, watchlist_ids)

    def set_default(self, watchlist_id: int) -> Watchlist:
        """Make a watchlist the default."""
        return self._store._make_default(self._scope.id, watchlist_id)

    def set_pinned(self, watchlist_id: int, pinned: bool = True) -> Watchlist:
        """Pin or unpin a watchlist."""
        return self._store._pin(self._scope.id, watchlist_id, pinned)

    def items(self, watchlist_id: int) -> builtins.list[WatchlistItem]:
        """Return what a watchlist follows."""
        return self._store._list_items(self._scope.id, watchlist_id)

    def holdings(self, account_id: int | None = None) -> builtins.list[HeldInstrument]:
        """Return what the user holds, each ticker once: the built-in "Your holdings" list."""
        from equicast._db._watchlists._held import _held

        return _held(self._database, user_id=self._scope.id, account_id=account_id)

    def memberships(self) -> dict[str, builtins.list[int]]:
        """Return, for each watched symbol, the ids of the watchlists that hold it."""
        return self._store._holding_lists(self._scope.id)

    def add_items(
        self,
        symbols: Iterable[str],
        watchlist_ids: Iterable[int] | None = None,
        price_of: _AddedPrice | None = None,
    ) -> dict[int, builtins.list[str]]:
        """Add symbols to watchlists, or to the default one; return those already there."""
        return self._store._add_symbols(self._scope.id, symbols, watchlist_ids, price_of)

    def update_note(self, watchlist_id: int, symbol: str, note: str) -> None:
        """Change the note on an item."""
        self._store._set_note(self._scope.id, watchlist_id, symbol, note)

    def remove_items(self, watchlist_id: int, symbols: Iterable[str]) -> None:
        """Stop following symbols in a watchlist."""
        self._store._remove_symbols(self._scope.id, watchlist_id, symbols)

    def reorder_items(self, watchlist_id: int, symbols: Iterable[str]) -> None:
        """Place the items in the order given."""
        self._store._order_symbols(self._scope.id, watchlist_id, symbols)

    def move_items(
        self, source_id: int, target_id: int, symbols: Iterable[str]
    ) -> builtins.list[str]:
        """Move items to another watchlist; return those it already had, which stay put."""
        return self._store._send(self._scope.id, source_id, target_id, symbols, move=True)

    def copy_items(
        self, source_id: int, target_id: int, symbols: Iterable[str]
    ) -> builtins.list[str]:
        """Copy items to another watchlist; return those it already had."""
        return self._store._send(self._scope.id, source_id, target_id, symbols, move=False)
