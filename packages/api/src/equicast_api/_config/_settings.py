"""The API settings, read from the ``*.api.toml`` files beside this module."""

import tomllib
from enum import StrEnum
from pathlib import Path

from equicast.screener import INSTRUMENT_TYPES, SORT_FIELDS

_DIR = Path(__file__).parent
_LIVE = tomllib.loads((_DIR / "live.api.toml").read_text(encoding="utf-8"))["live"]
_LOGGING = tomllib.loads((_DIR / "logging.api.toml").read_text(encoding="utf-8"))["logging"]
_SECURITY = tomllib.loads((_DIR / "security.api.toml").read_text(encoding="utf-8"))["security"]
_MARKET = tomllib.loads((_DIR / "market.api.toml").read_text(encoding="utf-8"))["market"]
_SCREENER = tomllib.loads((_DIR / "screener.api.toml").read_text(encoding="utf-8"))["screener"]

IDLE_SECONDS: int = _LIVE["idle_seconds"]
TICK_SECONDS: float = _LIVE["tick_seconds"]
MISS_BASE_SECONDS: float = _LIVE["miss_base_seconds"]
MISS_MAX_SECONDS: float = _LIVE["miss_max_seconds"]
PREFETCH_WORKERS: int = _LIVE["prefetch_workers"]
FETCH_TIMEOUT_SECONDS: float = _LIVE["fetch_timeout_seconds"]
FETCH_WORKERS: int = _LIVE["fetch_workers"]
PREFETCH_RECHECK_SECONDS: int = _LIVE["prefetch_recheck_seconds"]
REQUEST_ID_HEADER: str = _LOGGING["request_id_header"]
RATE_WINDOW_SECONDS: int = _LOGGING["rate_window_seconds"]
RATE_LIMIT: int = _LOGGING["rate_limit"]
MAX_MESSAGE: int = _LOGGING["max_message"]
MAX_STACK: int = _LOGGING["max_stack"]
MAX_SOURCE: int = _LOGGING["max_source"]
DOCS_PREFIXES: tuple[str, ...] = tuple(_SECURITY["docs_prefixes"])
API_CSP: str = _SECURITY["api_csp"]
HSTS: str = _SECURITY["hsts"]
SHUTDOWN_WAIT_SECONDS: float = _MARKET["shutdown_wait_seconds"]

# The members come from the Screener, so mypy cannot see them.
InstrumentType = StrEnum(  # type: ignore[misc]
    "InstrumentType", {value: value for value in INSTRUMENT_TYPES}
)
ScreenerSort = StrEnum(  # type: ignore[misc]
    "ScreenerSort", {value: value for value in SORT_FIELDS}
)

DEFAULT_TYPE = InstrumentType(_SCREENER["default_type"])
FUND_TYPE = InstrumentType(_SCREENER["fund_type"])
DEFAULT_SORT = ScreenerSort(_SCREENER["default_sort"])
