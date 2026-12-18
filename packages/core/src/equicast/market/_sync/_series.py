"""Intraday prices read from the market database, never waiting on the vendor."""

from __future__ import annotations

from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from equicast.market._models import IntradaySeries
    from equicast.market._store import _MarketStore


class _SeriesReader:
    """Reads of the stored intraday bars that put a symbol with none first in the sync's line."""

    _store: _MarketStore

    def request(self, symbols: list[str]) -> None:
        """Put symbols first in line; the sync defines it."""
        raise NotImplementedError

    def intraday(self, symbol: str, interval: str = "1h") -> IntradaySeries | None:
        """Return the stored bars of a symbol and the trading session they cover, oldest first.

        The caller never waits on the vendor: a symbol with no stored bars gives ``None`` and is put
        first in the sync's line, so a later call finds it. The session is ``None`` until the sync
        has stored it.
        """
        from datetime import datetime

        from equicast.market._models import IntradayBar, IntradaySeries

        key = symbol.upper()
        rows = self._store._intraday(key, interval)
        if not rows:
            self.request([key])
            return None
        bars = [
            IntradayBar(
                datetime.fromisoformat(r["time"]),
                r["open"],
                r["high"],
                r["low"],
                r["close"],
                r["volume"] or 0.0,
            )
            for r in rows
            if None not in (r["open"], r["high"], r["low"], r["close"])
        ]
        kept = self._store._document(key, "intraday_session")
        start = end = None
        if kept is not None:
            start, end = (datetime.fromisoformat(kept[0][name]) for name in ("start", "end"))
        return IntradaySeries(bars, start, end)
