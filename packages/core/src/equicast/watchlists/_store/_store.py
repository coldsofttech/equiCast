"""A user's watchlists and the items in them."""

from __future__ import annotations

from typing import TYPE_CHECKING

from equicast.watchlists._store._lists import _ListsStore, _now

if TYPE_CHECKING:
    from collections.abc import Callable, Iterable

    from equicast.models import WatchlistItem

    _AddedPrice = Callable[[str], tuple[float, str] | None]


class _WatchlistStore(_ListsStore):
    """Manage a user's watchlists and their items."""

    def _list_items(self, user_id: int, watchlist_id: int) -> list[WatchlistItem]:
        """Return the items of a watchlist in order.

        Raises:
            UnknownWatchlistError: If the user has no watchlist with this id.
        """
        from equicast.watchlists._mapping import _item_from_row

        self._require(user_id, watchlist_id)
        return [_item_from_row(row) for row in self._watchlists._items(watchlist_id)]

    def _add_symbols(
        self,
        user_id: int,
        symbols: Iterable[str],
        watchlist_ids: Iterable[int] | None = None,
        price_of: _AddedPrice | None = None,
    ) -> dict[int, list[str]]:
        """Add symbols to the given watchlists, or to the default one.

        ``price_of`` returns the price and currency of a symbol now, or ``None`` if unknown.
        Returns, for each watchlist, the symbols it already had, which are skipped.

        Raises:
            ValidationError: If there is no symbol, or one is empty or too long.
            UnknownWatchlistError: If the user has no watchlist with one of the ids.
        """
        from equicast.watchlists._validation import _validate_symbols

        cleaned = _validate_symbols(symbols)
        if watchlist_ids is None:
            targets = [row.id for row in self._ensure_default(user_id) if row.is_default]
        else:
            targets = list(dict.fromkeys(watchlist_ids))
            for watchlist_id in targets:
                self._require(user_id, watchlist_id)
        entries: list[tuple[str, float | None, str | None]] = []
        for symbol in cleaned:
            found = price_of(symbol) if price_of is not None else None
            entries.append((symbol, *(found or (None, None))))
        return self._watchlists._add_items(targets, entries, _now())

    def _set_note(self, user_id: int, watchlist_id: int, symbol: str, note: str) -> None:
        """Store the note of one item.

        Raises:
            ValidationError: If the note is too long.
            UnknownWatchlistError: If the user has no watchlist with this id.
            UnknownWatchlistItemError: If the watchlist does not have the symbol.
        """
        from equicast.watchlists._validation import _validate_note

        note = _validate_note(note)
        self._require(user_id, watchlist_id)
        self._watchlists._update_note(watchlist_id, symbol.strip().upper(), note, _now())

    def _remove_symbols(self, user_id: int, watchlist_id: int, symbols: Iterable[str]) -> None:
        """Remove symbols from a watchlist, all or nothing.

        Raises:
            UnknownWatchlistError: If the user has no watchlist with this id.
            UnknownWatchlistItemError: If the watchlist does not have one of the symbols.
        """
        from equicast.watchlists._validation import _validate_symbols

        cleaned = _validate_symbols(symbols)
        self._require(user_id, watchlist_id)
        self._watchlists._remove_items(watchlist_id, cleaned, _now())

    def _order_symbols(self, user_id: int, watchlist_id: int, symbols: Iterable[str]) -> None:
        """Place the items in the order given.

        Raises:
            ValidationError: If the symbols are not exactly those in the watchlist.
            UnknownWatchlistError: If the user has no watchlist with this id.
        """
        self._require(user_id, watchlist_id)
        cleaned = [symbol.strip().upper() for symbol in symbols]
        self._watchlists._reorder_items(watchlist_id, cleaned, _now())

    def _send(
        self,
        user_id: int,
        source_id: int,
        target_id: int,
        symbols: Iterable[str],
        *,
        move: bool,
    ) -> list[str]:
        """Move or copy symbols to another watchlist and return those it already had.

        Raises:
            ValidationError: If both ids are the same, or there is no symbol.
            UnknownWatchlistError: If the user has no watchlist with one of the ids.
            UnknownWatchlistItemError: If the source does not have one of the symbols.
        """
        from equicast.errors import ValidationError
        from equicast.watchlists._validation import _validate_symbols

        cleaned = _validate_symbols(symbols)
        if source_id == target_id:
            raise ValidationError("choose a different watchlist")
        self._require(user_id, source_id)
        self._require(user_id, target_id)
        return self._watchlists._transfer(source_id, target_id, cleaned, _now(), move=move)

    def _holding_lists(self, user_id: int) -> dict[str, list[int]]:
        """Return, for each symbol the user watches, the ids of the lists that hold it."""
        return self._watchlists._memberships(user_id)
