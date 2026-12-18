"""Answering from what the market sync stores, and storing what it has not fetched yet."""

from __future__ import annotations

from typing import TYPE_CHECKING, Any

from equicast.market._cache._decode import _LISTS, _bars_of
from equicast.market._cache._lookup import _is_fx

if TYPE_CHECKING:
    from collections.abc import Callable

    from equicast.market._db import _MarketDatabase
    from equicast.market._models import FundHoldings, PriceBar


class _SharedStore:
    """One copy of each symbol's data, shared by the market sync and the pages.

    A page reads what the sync stored. Only a symbol with nothing stored yet is fetched from the
    vendor, once, and kept in the same tables, so neither asks for it again until it is due.
    """

    def __init__(self, database: _MarketDatabase) -> None:
        from equicast.market._store import _MarketStore

        self._store = _MarketStore(database)

    def _remember(self, save: Callable[[], None]) -> None:
        """Keep what was just fetched, unless the database stays locked by the market sync.

        The answer is still returned and the sync stores the data on its own turn, so a busy
        database costs a later fetch, not a failed page.
        """
        from sqlalchemy.exc import OperationalError

        from equicast.market._logs import _logger

        try:
            save()
        except OperationalError as exc:
            _logger.debug("could not keep fetched data, the database is busy: %s", exc)

    def _done(self, symbol: str, dataset: str, oldest: str | None, newest: str | None) -> None:
        """Record the fetch, so the sync treats the dataset as fetched and refreshes it when due."""
        from equicast.market._sync._settings import _intervals
        from equicast.market._sync._steps import _later

        self._store._succeeded(symbol, dataset, _later(_intervals()[dataset]), oldest, newest)

    def history(self, symbol: str, fetch: Callable[[], list[PriceBar]]) -> list[PriceBar]:
        """Return every daily bar, oldest first; the stored ones once the full history is stored."""
        key = symbol.strip().upper()
        state = self._store._states([key]).get((key, "bars_full"))
        if state is not None and state[0]:
            return _bars_of(self._store._bars(key))
        found = fetch()

        def save() -> None:
            self._store._save_bars(key, found)
            days = [bar.day.isoformat() for bar in found]
            self._done(key, "bars_full", min(days, default=None), max(days, default=None))

        self._remember(save)
        return found

    def listing(self, dataset: str, symbol: str, fetch: Callable[[], list[Any]]) -> list[Any]:
        """Return a stored list (``news``, ``events`` or ``dividends``), fetching it if missing."""
        if _is_fx(symbol):
            return []
        key = symbol.strip().upper()
        kept = self._store._document(key, dataset)
        if kept is not None:
            return _LISTS[dataset](kept[0])
        found = fetch()

        def save() -> None:
            self._store._save_document(key, dataset, found)
            self._done(key, dataset, None, None)

        self._remember(save)
        return found

    def market_open(self, symbol: str, fetch: Callable[[], bool | None]) -> bool | None:
        """Return whether the market is open, from the sync's last answer while it is recent.

        An answer older than two refreshes is not trusted, as the sync may not have been running,
        so the vendor is asked and the answer kept.
        """
        from datetime import UTC, datetime

        from equicast.market._sync._settings import _intervals

        key = symbol.strip().upper()
        kept = self._store._document(key, "market_state")
        if kept is not None:
            age = datetime.now(UTC) - datetime.fromisoformat(kept[1])
            if age < _intervals()["market_state"] * 2:
                state: bool | None = kept[0]
                return state
        found = fetch()

        def save() -> None:
            self._store._save_document(key, "market_state", found)
            self._done(key, "market_state", None, None)

        self._remember(save)
        return found

    def fund_holdings(
        self, symbol: str, fetch: Callable[[], FundHoldings | None]
    ) -> FundHoldings | None:
        """Return what a fund holds; ``None`` if the vendor has no figures for it."""
        if _is_fx(symbol):
            return None
        key = symbol.strip().upper()
        kept = self._store._fund_holdings([key])
        if key in kept:
            return kept[key]
        found = fetch()

        def save() -> None:
            self._store._save_fund_holdings(key, found)
            self._done(key, "fund_holdings", None, None)

        self._remember(save)
        return found
