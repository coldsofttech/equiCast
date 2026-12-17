"""What the live price refresher keeps about each symbol it watches."""

from __future__ import annotations

import logging
import time
from dataclasses import dataclass
from datetime import UTC, datetime
from typing import TYPE_CHECKING, Any

if TYPE_CHECKING:
    from collections.abc import Callable

    from equicast.market import Quote

logger = logging.getLogger("equicast_api._live")


@dataclass
class _Watch:
    interval: float
    last_seen: float
    due: float
    quote: Quote | None = None
    updated: datetime | None = None
    #: How many times in a row the market could not price it, and when to ask again.
    misses: int = 0
    retry_at: float = 0.0

    def keep(self, quote: Quote) -> None:
        """Store a fresh quote, and wait a full interval before the next fetch."""
        self.quote, self.updated = quote, datetime.now(UTC)
        self.misses = 0
        self.due = time.monotonic() + self.interval


def _key(provider: str, symbol: str) -> tuple[str, str]:
    """Return the key a symbol is watched under: its provider and its trimmed, folded symbol."""
    return provider, symbol.strip().casefold()


def _delay(misses: int) -> float:
    """Return how long to leave a symbol alone after this many misses in a row."""
    from equicast_api._config import MISS_BASE_SECONDS, MISS_MAX_SECONDS

    return float(min(MISS_BASE_SECONDS * 2 ** (misses - 1), MISS_MAX_SECONDS))


def _logged(call: Callable[[], Any], default: Any, what: str) -> Any:
    """Run ``call``, and log a failure for ``what`` instead of raising it."""
    from equicast.errors import MarketDataError

    try:
        return call()
    except MarketDataError as exc:
        # Expected, such as no data for a delisted symbol: no traceback needed.
        logger.warning("live quote refresh failed for %s: %s", what, exc)
    except Exception:
        logger.warning("live quote refresh failed for %s", what, exc_info=True)
    return default
