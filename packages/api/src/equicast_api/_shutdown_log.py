"""Keep a normal quit quiet: requests cancelled at shutdown are not errors."""

from __future__ import annotations

import logging


class _CancelledRequestFilter(logging.Filter):
    """Drop the server's error for a request it cancelled because the app is closing."""

    def filter(self, record: logging.LogRecord) -> bool:
        """Return ``False`` for a cancelled request; every other record passes."""
        import asyncio

        info = record.exc_info
        cancelled = bool(info) and isinstance(info[1] if info else None, asyncio.CancelledError)
        return not (cancelled and "Exception in ASGI application" in record.getMessage())


def _quiet_cancelled_requests() -> None:
    """Add the filter to the server's error log once."""
    server_log = logging.getLogger("uvicorn.error")
    if not any(isinstance(item, _CancelledRequestFilter) for item in server_log.filters):
        server_log.addFilter(_CancelledRequestFilter())
