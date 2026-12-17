"""Getting the market vendor ready ahead of the first import, so its first search is not slow."""

from __future__ import annotations

import logging
from threading import Lock

_logger = logging.getLogger(__name__)
_lock = Lock()
_warmed = False


def _warm_market() -> None:
    """Make one small search, once per run, so the first import preview does not pay the vendor's
    start-up cost (a couple of seconds on the first call). A failure is only logged."""
    global _warmed
    with _lock:
        if _warmed:
            return
        _warmed = True
    try:
        from equicast.market import Provider

        from equicast_api._routers._v1._market._common import _shared_workspace

        _shared_workspace().market_search(Provider.YAHOO_FINANCE).quick_search("AAPL", 1)
    except Exception:
        _logger.warning("could not warm up the market data vendor", exc_info=True)
