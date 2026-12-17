"""The standalone app's HTTP behaviour, applied to the API's paths inside a host's app."""

from __future__ import annotations

from typing import TYPE_CHECKING, Any

if TYPE_CHECKING:
    from collections.abc import Awaitable, Callable

    from fastapi import FastAPI, Request
    from starlette.responses import Response
    from starlette.types import ASGIApp, ExceptionHandler, Receive, Scope, Send


class _ApiPathsOnly:
    """Run ``middleware`` for requests to the API; the host's other requests bypass it."""

    def __init__(
        self, app: ASGIApp, middleware: Callable[..., ASGIApp], options: dict[str, Any]
    ) -> None:
        self._app = app
        self._api = middleware(app, **options)

    async def __call__(self, scope: Scope, receive: Receive, send: Send) -> None:
        is_api = scope["type"] == "http" and _is_api_path(scope["path"])
        await (self._api if is_api else self._app)(scope, receive, send)


def _is_api_path(path: str) -> bool:
    """Return whether ``path`` belongs to the API rather than to the host application."""
    from equicast_api._routers._v1._paths import API_V1_PREFIX

    return path.startswith(f"{API_V1_PREFIX}/")


def _for_api_paths(
    handler: ExceptionHandler,
    fallback: ExceptionHandler | None,
) -> Callable[[Request, Exception], Awaitable[Response]]:
    """Answer API errors with ``handler`` and the host's with its own ``fallback``."""

    async def call(target: Any, request: Request, exc: Exception) -> Response:
        from inspect import iscoroutinefunction

        from starlette.concurrency import run_in_threadpool

        # Starlette allows both ``def`` and ``async def`` handlers.
        if iscoroutinefunction(target):
            response: Response = await target(request, exc)
        else:
            response = await run_in_threadpool(target, request, exc)
        return response

    async def handle(request: Request, exc: Exception) -> Response:
        from starlette.responses import PlainTextResponse

        if _is_api_path(request.url.path):
            return await call(handler, request, exc)
        if fallback is None:
            return PlainTextResponse("Internal Server Error", status_code=500)
        return await call(fallback, request, exc)

    return handle


def _install(app: FastAPI) -> None:
    """Give the API's paths in ``app`` its error format, request size limit and request log."""
    from equicast_api._config import get_settings
    from equicast_api._errors import register_error_handlers
    from equicast_api._logs import RequestIdMiddleware
    from equicast_api._security import BodyLimitMiddleware

    # Middleware added last runs first, as in create_app.
    max_bytes = get_settings().max_body_bytes
    app.add_middleware(
        _ApiPathsOnly, middleware=BodyLimitMiddleware, options={"max_bytes": max_bytes}
    )
    app.add_middleware(_ApiPathsOnly, middleware=RequestIdMiddleware, options={})

    host_handlers = dict(app.exception_handlers)
    register_error_handlers(app)
    for key, handler in list(app.exception_handlers.items()):
        if handler is not host_handlers.get(key):
            app.add_exception_handler(key, _for_api_paths(handler, host_handlers.get(key)))
