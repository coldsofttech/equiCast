"""The market data settings, read from vendor.market.toml."""

import tomllib
from dataclasses import dataclass
from pathlib import Path

_CONFIG = tomllib.loads((Path(__file__).parent / "vendor.market.toml").read_text(encoding="utf-8"))
_TTL = _CONFIG["cache_ttl_seconds"]

TIMEOUT_SECONDS: float = _CONFIG["http"]["timeout_seconds"]

FAVICON_URL: str = _CONFIG["icons"]["favicon_url"]
MAX_ICON_BYTES: int = _CONFIG["icons"]["max_bytes"]
MAX_NEWS_IMAGE_BYTES: int = _CONFIG["images"]["max_news_bytes"]
QUOTE_PATH: str = _CONFIG["yfinance"]["quote_path"]
EARNINGS_LIMIT: int = _CONFIG["yfinance"]["earnings_limit"]
MUTUAL_FUND: str = _CONFIG["yfinance"]["mutual_fund"]
FUND_TYPES: frozenset[str] = frozenset(_CONFIG["yfinance"]["fund_types"])
MIN_INTERVAL_SECONDS: float = _CONFIG["yfinance"]["min_interval_seconds"]
MAX_RETRIES: int = _CONFIG["yfinance"]["max_retries"]
BASE_DELAY_SECONDS: float = _CONFIG["yfinance"]["base_delay_seconds"]
MAX_DELAY_SECONDS: float = _CONFIG["yfinance"]["max_delay_seconds"]
SUMMARY_PATH: str = _CONFIG["yfinance"]["summary_path"]
CHART_PATH: str = _CONFIG["yfinance"]["chart_path"]
HISTORY_DAYS: int = _CONFIG["yfinance"]["history_days"]
BULK_RETRIES: int = _CONFIG["yfinance"]["bulk_retries"]
BULK_RETRY_SECONDS: float = _CONFIG["yfinance"]["bulk_retry_seconds"]
ISIN_LENGTH: int = _CONFIG["yfinance"]["isin_length"]
INTRADAY_PERIODS: dict[str, str] = _CONFIG["yfinance"]["intraday_periods"]
NEWS_COUNT: int = _CONFIG["yfinance"]["news_count"]
UNSUPPORTED_TYPES: frozenset[str] = frozenset(_CONFIG["yfinance"]["unsupported_types"])

_HOSTS = _CONFIG["hosts"]

COMPANY_DIR: str = _HOSTS["company_dir"]
APP_DIR: str = _HOSTS["app_dir"]
CONFIG_DIR: str = _HOSTS["config_dir"]
HOSTS_FILE: str = _HOSTS["file"]
DEFAULT_HOSTS: tuple[str, ...] = tuple(_HOSTS["defaults"])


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
    icon: float = _TTL["icon"]
