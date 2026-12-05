"""The API settings, read from the ``*.api.toml`` files beside this module."""

import tomllib
from enum import StrEnum
from pathlib import Path

_DIR = Path(__file__).parent
_LIVE = tomllib.loads((_DIR / "live.api.toml").read_text(encoding="utf-8"))["live"]
_LOGGING = tomllib.loads((_DIR / "logging.api.toml").read_text(encoding="utf-8"))["logging"]
_SECURITY = tomllib.loads((_DIR / "security.api.toml").read_text(encoding="utf-8"))["security"]
_MARKET = tomllib.loads((_DIR / "market.api.toml").read_text(encoding="utf-8"))["market"]
_SCREENER = tomllib.loads((_DIR / "screener.api.toml").read_text(encoding="utf-8"))["screener"]

IDLE_SECONDS: int = _LIVE["idle_seconds"]
TICK_SECONDS: float = _LIVE["tick_seconds"]
REQUEST_ID_HEADER: str = _LOGGING["request_id_header"]
RATE_WINDOW_SECONDS: int = _LOGGING["rate_window_seconds"]
RATE_LIMIT: int = _LOGGING["rate_limit"]
MAX_MESSAGE: int = _LOGGING["max_message"]
MAX_STACK: int = _LOGGING["max_stack"]
MAX_SOURCE: int = _LOGGING["max_source"]
DOCS_PREFIXES: tuple[str, ...] = tuple(_SECURITY["docs_prefixes"])
API_CSP: str = _SECURITY["api_csp"]
HSTS: str = _SECURITY["hsts"]
ICON_URL: str = _MARKET["icon_url"]
CACHE_DIR: str = _MARKET["cache_dir"]
SCREENER_DIR: str = _MARKET["screener_dir"]
SCREENER_DB: str = _MARKET["screener_db"]
MARKET_DIR: str = _MARKET["market_dir"]
SHUTDOWN_WAIT_SECONDS: float = _MARKET["shutdown_wait_seconds"]

# The members come from the TOML file, so mypy cannot see them.
InstrumentType = StrEnum(  # type: ignore[misc]
    "InstrumentType", {value: value for value in _SCREENER["instrument_types"]}
)
ScreenerSort = StrEnum(  # type: ignore[misc]
    "ScreenerSort", {value: value for value in _SCREENER["sort_fields"]}
)
