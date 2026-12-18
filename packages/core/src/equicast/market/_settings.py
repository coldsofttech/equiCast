"""The market data settings, read from vendor.market.toml and yfinance.market.toml."""

from __future__ import annotations

from dataclasses import dataclass

from equicast._config import _catalog as catalog

_CONFIG = catalog._read_toml("vendor.market.toml")
_YFINANCE = catalog._read_toml("yfinance.market.toml")["yfinance"]
_TTL = _CONFIG["cache_ttl_seconds"]

_COMPRESS_FROM: int = _CONFIG["cache"]["compress_from"]
_COMPRESSION_LEVEL: int = _CONFIG["cache"]["compression_level"]

_TIMEOUT_SECONDS: float = _CONFIG["http"]["timeout_seconds"]
_IMAGE_USER_AGENT: str = _CONFIG["http"]["image_user_agent"]

_FAVICON_URL: str = _CONFIG["icons"]["favicon_url"]
_MAX_ICON_BYTES: int = _CONFIG["icons"]["max_bytes"]
_MAX_NEWS_IMAGE_BYTES: int = _CONFIG["images"]["max_news_bytes"]
_NEWS_KEEP_DAYS: int = _CONFIG["images"]["news_keep_days"]
_MAX_NEWS_STORED: int = _CONFIG["images"]["max_news_stored"]
_QUOTE_PATH: str = _YFINANCE["quote_path"]
_EARNINGS_LIMIT: int = _YFINANCE["earnings_limit"]
_MUTUAL_FUND: str = _YFINANCE["mutual_fund"]
_FUND_TYPES: frozenset[str] = frozenset(_YFINANCE["fund_types"])
_FUND_SECTORS: dict[str, str] = _YFINANCE["fund_sectors"]
_MAX_CONCURRENT: int = _YFINANCE["max_concurrent"]
_MIN_INTERVAL_SECONDS: float = _YFINANCE["min_interval_seconds"]
_FOREGROUND_SLOTS: int = _YFINANCE["foreground_slots"]
_HISTORY_MAX_CONCURRENT: int = _YFINANCE["history_max_concurrent"]
_HISTORY_MIN_INTERVAL_SECONDS: float = _YFINANCE["history_min_interval_seconds"]
_RATE_LIMIT_PAUSE_SECONDS: float = _YFINANCE["rate_limit_pause_seconds"]
_RAMP_UP_AFTER: int = _YFINANCE["ramp_up_after"]
_MAX_RETRIES: int = _YFINANCE["max_retries"]
_FAILURE_MEMORY_SECONDS: float = _YFINANCE["failure_memory_seconds"]
_BASE_DELAY_SECONDS: float = _YFINANCE["base_delay_seconds"]
_MAX_DELAY_SECONDS: float = _YFINANCE["max_delay_seconds"]
_SUMMARY_PATH: str = _YFINANCE["summary_path"]
_CHART_PATH: str = _YFINANCE["chart_path"]
_HISTORY_DAYS: int = _YFINANCE["history_days"]
_BULK_RETRIES: int = _YFINANCE["bulk_retries"]
_BULK_RETRY_SECONDS: float = _YFINANCE["bulk_retry_seconds"]
_ISIN_LENGTH: int = _YFINANCE["isin_length"]
_INTRADAY_PERIODS: dict[str, str] = _YFINANCE["intraday_periods"]
_NEWS_COUNT: int = _YFINANCE["news_count"]
_UNSUPPORTED_TYPES: frozenset[str] = frozenset(_YFINANCE["unsupported_types"])
_QUOTE_FIELDS: str = ",".join(_YFINANCE["quote_fields"])

_HOSTS = _CONFIG["hosts"]

_COMPANY_DIR: str = _HOSTS["company_dir"]
_APP_DIR: str = _HOSTS["app_dir"]
_CONFIG_DIR: str = _HOSTS["config_dir"]
_HOSTS_FILE: str = _HOSTS["file"]
_DEFAULT_HOSTS: tuple[str, ...] = tuple(_HOSTS["defaults"])


@dataclass(frozen=True)
class CacheTtls:
    """How long, in seconds, each kind of answer is kept before the vendor is asked again."""

    search: float = _TTL["search"]
    details: float = _TTL["details"]
    profile: float = _TTL["profile"]
    fundamentals: float = _TTL["fundamentals"]
    history: float = _TTL["history"]
    news: float = _TTL["news"]
    events: float = _TTL["events"]
    dividends: float = _TTL["dividends"]
    market_open: float = _TTL["market_open"]
    ex_dividend: float = _TTL["ex_dividend"]
    fund_holdings: float = _TTL["fund_holdings"]
    icon: float = _TTL["icon"]
    icon_missing: float = _TTL["icon_missing"]
    missing: float = _TTL["missing"]
