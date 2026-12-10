"""Reads and writes of watchlists and their items."""

from __future__ import annotations

from equicast._db._watchlists._items import _ItemsPart


class _WatchlistRepository(_ItemsPart):
    """Store and look up a user's watchlists."""

    def _transfer(
        self, source_id: int, target_id: int, symbols: list[str], now: str, *, move: bool
    ) -> list[str]:
        """Copy or move items to another list, all or nothing.

        A symbol the target already has is skipped, and stays in the source. Returns those.

        Raises:
            UnknownWatchlistItemError: If the source does not have one of the symbols.
        """
        from equicast._db.models import WatchlistItemTable

        skipped: list[str] = []
        with self._database.session() as session:
            items = self._require(self._stored(session, source_id), symbols)
            target = self._stored(session, target_id)
            position = self._next_position(target)
            for item in items:
                if item.symbol.casefold() in target:
                    skipped.append(item.symbol)
                    continue
                session.add(
                    WatchlistItemTable(
                        watchlist_id=target_id,
                        symbol=item.symbol,
                        position=position,
                        note=item.note,
                        added_at=item.added_at,
                        added_price=item.added_price,
                        added_currency=item.added_currency,
                    )
                )
                position += 1
                if move:
                    session.delete(item)
            if len(skipped) < len(items):
                self._touch(session, target_id, now)
                if move:
                    self._touch(session, source_id, now)
            session.commit()
        return skipped
