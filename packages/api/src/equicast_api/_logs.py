"""A request ID on every response, a line per request, and the start of file logging."""

from __future__ import annotations

import logging
from contextvars import ContextVar
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from starlette.types import ASGIApp, Message, Receive, Scope, Send

logger = logging.getLogger("equicast.api")

_request_id_var: ContextVar[str] = ContextVar("request_id", default="-")


def start_logging() -> None:
    """Send every package's log records to its file, at the level stored in the app's settings.

    Call it once from the process that serves the API: the standalone server or the desktop app.
    Without a readable setting the level is ``WARNING``.
    """
    from equicast import DEFAULT_LOG_LEVEL, setup_logging

    from equicast_api._sessions import get_equicast

    try:
        level = get_equicast().log_level()
    except Exception:  # the app still starts, at the default level
        level = DEFAULT_LOG_LEVEL
    from equicast_api._shutdown_log import _quiet_cancelled_requests

    setup_logging(level)
    _quiet_cancelled_requests()
    logger.info("logging started at %s", level)


class RequestIdMiddleware:
    """Reuse the caller's ``X-Request-ID`` or create one, and return it on the response.

    Each request is logged at ``INFO`` (``WARNING`` for a server error): method, path and status
    only, never the query string or the body.

    This is a plain ASGI middleware, so a request cancelled while the server stops passes through
    unchanged instead of being re-raised without its message.
    """

    def __init__(self, app: ASGIApp) -> None:
        self.app = app

    async def __call__(self, scope: Scope, receive: Receive, send: Send) -> None:
        if scope["type"] != "http":
            await self.app(scope, receive, send)
            return

        import uuid

        from starlette.datastructures import Headers, MutableHeaders

        from equicast_api._config import REQUEST_ID_HEADER

        request_id = Headers(scope=scope).get(REQUEST_ID_HEADER) or uuid.uuid4().hex

        async def send_with_id(message: Message) -> None:
            if message["type"] == "http.response.start":
                status = message["status"]
                MutableHeaders(scope=message)[REQUEST_ID_HEADER] = request_id
                logger.log(
                    logging.WARNING if status >= 500 else logging.INFO,
                    "%s %s -> %d (request %s)",
                    scope["method"],
                    scope["path"],
                    status,
                    request_id,
                )
            await send(message)

        token = _request_id_var.set(request_id)
        try:
            await self.app(scope, receive, send_with_id)
        finally:
            _request_id_var.reset(token)
