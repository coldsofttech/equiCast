"""Whether a market is open, asked once per exchange rather than once per symbol."""

from __future__ import annotations

import threading
import time
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from equicast.market._provider import MarketDataProvider
    from equicast.market._store import _MarketStore

_LOCK = threading.Lock()
# The last answer for each exchange, as ``(when, open)`` on the monotonic clock.
_SEEN: dict[str, tuple[float, bool | None]] = {}


def _fetch_market_state(
    provider: MarketDataProvider, symbol: str, store: _MarketStore
) -> bool | None:
    """Return whether the symbol's market is open, sharing one vendor answer across an exchange.

    Every symbol on an exchange has the same state, so the vendor is asked for one of them and the
    others reuse that answer for half a refresh. A symbol whose exchange is not stored yet is asked
    about on its own.
    """
    from equicast.market._sync._settings import _intervals

    exchange = store._exchanges([symbol]).get(symbol)
    fresh = _intervals()["market_state"].total_seconds() / 2
    if exchange:
        with _LOCK:
            seen = _SEEN.get(exchange)
        if seen is not None and time.monotonic() - seen[0] < fresh:
            return seen[1]
    state = provider.market_open(symbol)
    if exchange:
        with _LOCK:
            _SEEN[exchange] = (time.monotonic(), state)
    return state
