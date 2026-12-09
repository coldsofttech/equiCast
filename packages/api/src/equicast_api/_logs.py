"""A request ID on every response, a line per request, and the start of file logging."""

from __future__ import annotations

import logging
from contextvars import ContextVar
from typing import TYPE_CHECKING

from starlette.middleware.base import BaseHTTPMiddleware

if TYPE_CHECKING:
    from collections.abc import Awaitable, Callable

    from starlette.requests import Request
    from starlette.responses import Response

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
    setup_logging(level)
    logger.info("logging started at %s", level)


class RequestIdMiddleware(BaseHTTPMiddleware):
    """Reuse the caller's ``X-Request-ID`` or create one, and return it on the response.

    Each request is logged at ``INFO`` (``WARNING`` for a server error): method, path and status
    only, never the query string or the body.
    """

    async def dispatch(
        self, request: Request, call_next: Callable[[Request], Awaitable[Response]]
    ) -> Response:
        import uuid

        from equicast_api._config import REQUEST_ID_HEADER

        request_id = request.headers.get(REQUEST_ID_HEADER) or uuid.uuid4().hex
        token = _request_id_var.set(request_id)
        try:
            response = await call_next(request)
        finally:
            _request_id_var.reset(token)
        response.headers[REQUEST_ID_HEADER] = request_id
        logger.log(
            logging.WARNING if response.status_code >= 500 else logging.INFO,
            "%s %s -> %d (request %s)",
            request.method,
            request.url.path,
            response.status_code,
            request_id,
        )
        return response
