"""Application factory."""

from __future__ import annotations

from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from fastapi import FastAPI


def create_app(*, embedded: bool = False) -> FastAPI:
    """Build the application. Tests call this to get a fresh app.

    ``embedded=True`` is for hosting under Cornea, whose security gate already authenticates every
    request: API-key authentication and the duplicate response headers are left out. A standalone
    app refuses to start without an API key unless ``EQUICAST_API_AUTH_MODE=none``.
    """
    import fastapi
    from equicast import __version__
    from fastapi.middleware.cors import CORSMiddleware

    from equicast_api._auth import authenticate, embedded_principal
    from equicast_api._config import get_settings
    from equicast_api._errors import register_error_handlers
    from equicast_api._logs import RequestIdMiddleware
    from equicast_api._routers import _health, _v1
    from equicast_api._routers._v1._paths import API_V1_PREFIX
    from equicast_api._security import BodyLimitMiddleware, SecurityHeadersMiddleware

    settings = get_settings()
    if not embedded:
        settings.check_auth()

    app = fastapi.FastAPI(
        title="example-api",
        version=__version__,
        description="Example HTTP API built on **equicast**.",
        docs_url="/docs" if settings.docs_enabled else None,
        redoc_url="/redoc" if settings.docs_enabled else None,
        openapi_url="/openapi.json" if settings.docs_enabled else None,
    )

    # Middleware added last runs first, so the order below reads from innermost to outermost:
    # body limit, security headers, request ID, CORS.
    app.add_middleware(BodyLimitMiddleware, max_bytes=settings.max_body_bytes)
    if not embedded:
        app.add_middleware(SecurityHeadersMiddleware)
    app.add_middleware(RequestIdMiddleware)
    if settings.cors_origins:
        app.add_middleware(
            CORSMiddleware,
            allow_origins=settings.cors_origins,
            allow_methods=["GET", "POST", "PUT", "PATCH", "DELETE"],
            allow_headers=["Content-Type", "X-API-Key", "Authorization"],
        )
    register_error_handlers(app)
    app.include_router(_health.router)
    app.include_router(_v1.router, prefix=API_V1_PREFIX)
    if embedded:
        app.dependency_overrides[authenticate] = embedded_principal
    return app
