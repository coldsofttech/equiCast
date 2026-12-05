"""The API's settings: environment variables (``env``) and the TOML files (``settings``)."""

from importlib import import_module
from typing import TYPE_CHECKING, Any

if TYPE_CHECKING:
    from equicast_api.config.env import AuthMode, Settings, get_settings
    from equicast_api.config.settings import (
        API_CSP,
        CACHE_DIR,
        DOCS_PREFIXES,
        HSTS,
        ICON_URL,
        IDLE_SECONDS,
        MARKET_DIR,
        MAX_MESSAGE,
        MAX_SOURCE,
        MAX_STACK,
        RATE_LIMIT,
        RATE_WINDOW_SECONDS,
        REQUEST_ID_HEADER,
        SCREENER_DB,
        SCREENER_DIR,
        SHUTDOWN_WAIT_SECONDS,
        TICK_SECONDS,
        InstrumentType,
        ScreenerSort,
    )

_SOURCES = {
    "AuthMode": "equicast_api.config.env",
    "Settings": "equicast_api.config.env",
    "get_settings": "equicast_api.config.env",
    "IDLE_SECONDS": "equicast_api.config.settings",
    "TICK_SECONDS": "equicast_api.config.settings",
    "REQUEST_ID_HEADER": "equicast_api.config.settings",
    "DOCS_PREFIXES": "equicast_api.config.settings",
    "API_CSP": "equicast_api.config.settings",
    "HSTS": "equicast_api.config.settings",
    "ICON_URL": "equicast_api.config.settings",
    "CACHE_DIR": "equicast_api.config.settings",
    "MARKET_DIR": "equicast_api.config.settings",
    "SHUTDOWN_WAIT_SECONDS": "equicast_api.config.settings",
    "SCREENER_DB": "equicast_api.config.settings",
    "SCREENER_DIR": "equicast_api.config.settings",
    "InstrumentType": "equicast_api.config.settings",
    "ScreenerSort": "equicast_api.config.settings",
    "RATE_LIMIT": "equicast_api.config.settings",
    "MAX_MESSAGE": "equicast_api.config.settings",
    "MAX_STACK": "equicast_api.config.settings",
    "MAX_SOURCE": "equicast_api.config.settings",
    "RATE_WINDOW_SECONDS": "equicast_api.config.settings",
}

__all__ = [
    "API_CSP",
    "CACHE_DIR",
    "DOCS_PREFIXES",
    "HSTS",
    "ICON_URL",
    "IDLE_SECONDS",
    "MARKET_DIR",
    "MAX_MESSAGE",
    "MAX_SOURCE",
    "MAX_STACK",
    "RATE_LIMIT",
    "RATE_WINDOW_SECONDS",
    "REQUEST_ID_HEADER",
    "SCREENER_DB",
    "SCREENER_DIR",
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
