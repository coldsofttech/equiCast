"""The API's settings: environment variables (``env``) and the TOML files (``settings``)."""

from importlib import import_module
from typing import TYPE_CHECKING, Any

if TYPE_CHECKING:
    from equicast_api._config._env import AuthMode, Settings, get_settings
    from equicast_api._config._settings import (
        API_CSP,
        DEFAULT_SORT,
        DEFAULT_TYPE,
        DOCS_PREFIXES,
        FETCH_TIMEOUT_SECONDS,
        FETCH_WORKERS,
        FUND_TYPE,
        HSTS,
        IDLE_SECONDS,
        MAX_MESSAGE,
        MAX_SOURCE,
        MAX_STACK,
        MISS_BASE_SECONDS,
        MISS_MAX_SECONDS,
        PREFETCH_RECHECK_SECONDS,
        PREFETCH_WORKERS,
        RATE_LIMIT,
        RATE_WINDOW_SECONDS,
        REQUEST_ID_HEADER,
        SHUTDOWN_WAIT_SECONDS,
        TICK_SECONDS,
        InstrumentType,
        ScreenerSort,
    )

_SOURCES = {
    "AuthMode": "equicast_api._config._env",
    "Settings": "equicast_api._config._env",
    "get_settings": "equicast_api._config._env",
    "MISS_BASE_SECONDS": "equicast_api._config._settings",
    "MISS_MAX_SECONDS": "equicast_api._config._settings",
    "PREFETCH_RECHECK_SECONDS": "equicast_api._config._settings",
    "PREFETCH_WORKERS": "equicast_api._config._settings",
    "IDLE_SECONDS": "equicast_api._config._settings",
    "FETCH_TIMEOUT_SECONDS": "equicast_api._config._settings",
    "FETCH_WORKERS": "equicast_api._config._settings",
    "TICK_SECONDS": "equicast_api._config._settings",
    "REQUEST_ID_HEADER": "equicast_api._config._settings",
    "DOCS_PREFIXES": "equicast_api._config._settings",
    "API_CSP": "equicast_api._config._settings",
    "HSTS": "equicast_api._config._settings",
    "SHUTDOWN_WAIT_SECONDS": "equicast_api._config._settings",
    "InstrumentType": "equicast_api._config._settings",
    "ScreenerSort": "equicast_api._config._settings",
    "RATE_LIMIT": "equicast_api._config._settings",
    "MAX_MESSAGE": "equicast_api._config._settings",
    "MAX_STACK": "equicast_api._config._settings",
    "MAX_SOURCE": "equicast_api._config._settings",
    "RATE_WINDOW_SECONDS": "equicast_api._config._settings",
    "DEFAULT_TYPE": "equicast_api._config._settings",
    "FUND_TYPE": "equicast_api._config._settings",
    "DEFAULT_SORT": "equicast_api._config._settings",
}

__all__ = [
    "API_CSP",
    "DEFAULT_SORT",
    "DEFAULT_TYPE",
    "DOCS_PREFIXES",
    "FETCH_TIMEOUT_SECONDS",
    "FETCH_WORKERS",
    "FUND_TYPE",
    "HSTS",
    "IDLE_SECONDS",
    "MAX_MESSAGE",
    "MAX_SOURCE",
    "MAX_STACK",
    "MISS_BASE_SECONDS",
    "MISS_MAX_SECONDS",
    "PREFETCH_RECHECK_SECONDS",
    "PREFETCH_WORKERS",
    "RATE_LIMIT",
    "RATE_WINDOW_SECONDS",
    "REQUEST_ID_HEADER",
    "SHUTDOWN_WAIT_SECONDS",
    "TICK_SECONDS",
    "AuthMode",
    "InstrumentType",
    "ScreenerSort",
    "Settings",
    "get_settings",
]


def __getattr__(name: str) -> Any:
    if name in _SOURCES:
        return getattr(import_module(_SOURCES[name]), name)
    raise AttributeError(f"module {__name__!r} has no attribute {name!r}")
