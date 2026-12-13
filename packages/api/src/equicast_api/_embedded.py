"""Hosting the API inside another process, such as the desktop app."""

from __future__ import annotations

import os
from contextlib import contextmanager
from dataclasses import dataclass
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from collections.abc import Iterator

    from fastapi import APIRouter, FastAPI


@dataclass(frozen=True)
class _EmbeddedApi:
    """What a host needs to serve the API."""

    router: APIRouter
    """The ``/v1`` routes, to mount under the host's ``/api`` prefix."""

    def install(self, app: FastAPI) -> None:
        """Add the API's error format, request size limit and request log to ``app``.

        Only requests under ``/api/v1`` are affected. Call it before ``app`` starts serving.
        """
        from equicast_api._embedded_http import _install

        _install(app)


def _refresh_in_background() -> None:
    """Fetch the community lists, then refresh the Screener's data if it is due.

    The app works from the cached or shipped lists meanwhile.
    """
    from equicast import CommunityFundFamilies, CommunityIndexProviders, CommunityTickers

    from equicast_api._lifecycle import _start_due_syncs
    from equicast_api._routers._v1._users._isin import _get_isin_store
    from equicast_api._sessions import get_equicast

    families = CommunityFundFamilies()
    families.apply()
    providers = CommunityIndexProviders()
    providers.apply()
    tickers = CommunityTickers()
    tickers.apply()
    _get_isin_store(get_equicast()).refresh_community()
    families.refresh_and_apply()
    providers.refresh_and_apply()
    tickers.refresh_and_apply()
    # With the community's tickers in, refresh the Screener's data if its refresh mode says it is
    # due.
    _start_due_syncs()


@contextmanager
def embedded_api() -> Iterator[_EmbeddedApi]:
    """Run the API inside a host that serves it and authenticates every request itself.

    Yields an object with ``router`` to mount and ``install(app)`` to call on the host's FastAPI
    app. API-key authentication
    is switched off for the whole process, so only use this behind the host's own security gate.
    On entry logging starts and the community lists and any due Screener data are refreshed in
    the background; on exit the Screener is stopped and its caches are saved.
    """
    import threading

    from fastapi import APIRouter

    from equicast_api._config import AuthMode, get_settings
    from equicast_api._lifecycle import _shutdown_screener
    from equicast_api._logs import start_logging
    from equicast_api._routers import _v1

    os.environ["EQUICAST_API_AUTH_MODE"] = AuthMode.NONE
    get_settings.cache_clear()
    start_logging()
    router = APIRouter(prefix="/v1")
    router.include_router(_v1.router)
    threading.Thread(target=_refresh_in_background, daemon=True).start()
    try:
        yield _EmbeddedApi(router)
    finally:
        _shutdown_screener()
