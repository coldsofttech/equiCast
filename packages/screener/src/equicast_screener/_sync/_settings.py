"""The Screener's refresh settings, read from ``sync.screener.toml``."""

from __future__ import annotations

from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from typing import Any

    BATCH_SIZE: int
    ROW_FRESH_HOURS: int
    RETRY_UNKNOWN_DAYS: int
    MAX_LOOKUP_FAILURES: int
    LOOKUP_CHUNK: int
    FUNDAMENTALS_FRESH_DAYS: int
    CAGR_FRESH_DAYS: int
    PROFILE_FRESH_DAYS: int
    DEFAULT_MODE: str
    DEFAULT_THREADS: int
    MODE_DAYS: dict[str, int]
    REFRESH_MODES: tuple[str, ...]
    MAX_MARKET_CAP_USD: float
    MAX_PAGE_SIZE: int
    MAX_OFFSET: int
    DOWNLOAD_POLL_SECONDS: float
    SCOPE_FIELDS: tuple[str, ...]
    DEFAULT_SCOPE_LIMIT: int
    FALLBACK_REGION: str
    LOOKUPS_PER_SECOND: float
    MIN_MEASURED_LOOKUPS: int
    _RATE_LIMIT_WAITS: tuple[float, ...]

_HOUR = 3600
_DAY = 24 * _HOUR


def __getattr__(name: str) -> Any:
    """Read the settings from ``sync.screener.toml`` on first use, then keep them on the module."""
    from equicast_screener._config import _settings

    values = _settings()
    refresh = values["refresh"]
    mode_days = {"daily": refresh["daily_days"], "weekly": refresh["weekly_days"]}
    loaded: dict[str, Any] = {
        "_RATE_LIMIT_WAITS": tuple(values["rate_limit"]["waits"]),
        "BATCH_SIZE": refresh["batch_size"],
        "ROW_FRESH_HOURS": values["freshness"]["row_fresh_hours"],
        "RETRY_UNKNOWN_DAYS": values["freshness"]["retry_unknown_days"],
        "MAX_LOOKUP_FAILURES": values["lookup"]["max_failures"],
        "LOOKUP_CHUNK": values["lookup"]["chunk"],
        "FUNDAMENTALS_FRESH_DAYS": values["freshness"]["fundamentals_fresh_days"],
        "CAGR_FRESH_DAYS": values["freshness"]["cagr_fresh_days"],
        "PROFILE_FRESH_DAYS": values["freshness"]["profile_fresh_days"],
        "DEFAULT_MODE": refresh["default_mode"],
        "DEFAULT_THREADS": refresh["default_threads"],
        "MODE_DAYS": mode_days,
        "REFRESH_MODES": (*mode_days, "manual"),
        "MAX_MARKET_CAP_USD": values["market_cap"]["max_usd"],
        "MAX_PAGE_SIZE": values["query"]["max_page_size"],
        "MAX_OFFSET": values["query"]["max_offset"],
        "DOWNLOAD_POLL_SECONDS": values["download"]["poll_seconds"],
        "SCOPE_FIELDS": tuple(values["scope"]["fields"]),
        "DEFAULT_SCOPE_LIMIT": values["scope"]["default_limit"],
        "FALLBACK_REGION": values["scope"]["fallback_region"],
        "LOOKUPS_PER_SECOND": values["scope"]["lookups_per_second"],
        "MIN_MEASURED_LOOKUPS": values["scope"]["min_measured"],
    }
    if name not in loaded:
        raise AttributeError(f"module {__name__!r} has no attribute {name!r}")
    globals().update(loaded)
    return loaded[name]
