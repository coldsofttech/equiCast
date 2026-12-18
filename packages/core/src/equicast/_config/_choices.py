"""The choices an account's settings can take, read from the TOML files, and their checks."""

from __future__ import annotations

from typing import TYPE_CHECKING

from equicast._config import _catalog as catalog
from equicast.market.providers import Provider
from equicast.models.settings import Choice, Currency, IncomeTaxBand, NewsWindow

if TYPE_CHECKING:
    from equicast.models.settings import GeneralSettings, MarketSettings

CURRENCIES = tuple(
    Currency(**entry) for entry in catalog._section("currencies", catalog._PREFERENCES)["types"]
)
CURRENCY_CODES = tuple(currency.code for currency in CURRENCIES)
TRANSACTION_TYPES = tuple(
    Choice(**entry)
    for entry in catalog._section("transaction_types", catalog._PREFERENCES)["types"]
)
TRANSACTION_TYPE_CODES = tuple(item.code for item in TRANSACTION_TYPES)
TAX_RESIDENCIES = tuple(
    Choice(**entry) for entry in catalog._section("tax_residencies", catalog._PREFERENCES)["types"]
)
TAX_RESIDENCY_CODES = tuple(item.code for item in TAX_RESIDENCIES)
ACCOUNT_TYPES = tuple(
    Choice(**entry) for entry in catalog._section("account_types", catalog._ACCOUNTS)["types"]
)
ACCOUNT_TYPE_CODES = tuple(item.code for item in ACCOUNT_TYPES)
INCOME_TAX_BANDS = tuple(
    IncomeTaxBand(**entry)
    for entry in catalog._section("income_tax_bands", catalog._PREFERENCES)["types"]
)
INCOME_TAX_BAND_CODES = tuple(band.code for band in INCOME_TAX_BANDS)

NEWS_DAYS = tuple(
    NewsWindow(**entry) for entry in catalog._section("news_days", catalog._MARKET)["types"]
)
NEWS_DAY_VALUES = tuple(item.days for item in NEWS_DAYS)
PRICE_PERIODS = tuple(
    Choice(**entry) for entry in catalog._section("price_periods", catalog._MARKET)["types"]
)
PRICE_PERIOD_CODES = tuple(item.code for item in PRICE_PERIODS)
_LIVE_REFRESH = catalog._section("live_refresh_minutes", catalog._PREFERENCES)
MIN_LIVE_REFRESH_MINUTES: int = _LIVE_REFRESH["min"]
MAX_LIVE_REFRESH_MINUTES: int = _LIVE_REFRESH["max"]
MARKET_PROVIDERS = tuple(provider.value for provider in Provider)
PAGE_SIZES: tuple[int, ...] = (5, 10, 25, 50, 100)
DASHBOARD_ACCOUNT_SORTS: tuple[str, ...] = (
    "value",
    "invested",
    "profit",
    "loss",
    "return_best",
    "return_worst",
    "day_change",
    "holdings",
)
DASHBOARD_GOAL_SORTS: tuple[str, ...] = (
    "order",
    "percent_high",
    "percent_low",
    "date_earliest",
    "date_latest",
)


def _validate_general(settings: GeneralSettings) -> None:
    """Raise ``ValidationError`` if a value is not one of the supported choices."""
    from equicast.errors import ValidationError

    choices = (
        ("currency", settings.currency, CURRENCY_CODES),
        ("transaction type", settings.transaction_type, TRANSACTION_TYPE_CODES),
        ("tax residency", settings.tax_residency, TAX_RESIDENCY_CODES),
        ("income tax band", settings.income_tax_band, INCOME_TAX_BAND_CODES),
    )
    for name, value, allowed in choices:
        if value not in allowed:
            raise ValidationError(f"{name} must be one of: {', '.join(allowed)}")
    if settings.page_size is not None and settings.page_size not in PAGE_SIZES:
        raise ValidationError(f"page size must be one of: {', '.join(map(str, PAGE_SIZES))}")
    if settings.holding_card_style not in (None, "normal", "slim"):
        raise ValidationError("holding card style must be one of: normal, slim")
    if settings.dashboard_accounts_sort not in (None, *DASHBOARD_ACCOUNT_SORTS):
        raise ValidationError(
            f"dashboard accounts sort must be one of: {', '.join(DASHBOARD_ACCOUNT_SORTS)}"
        )
    if settings.dashboard_goals_sort not in (None, *DASHBOARD_GOAL_SORTS):
        raise ValidationError(
            f"dashboard goals sort must be one of: {', '.join(DASHBOARD_GOAL_SORTS)}"
        )


def _validate_market(settings: MarketSettings) -> None:
    """Raise ``ValidationError`` if a value is not one of the supported choices."""
    from equicast.errors import ValidationError

    choices = (
        ("news days", settings.news_days, NEWS_DAY_VALUES),
        ("market provider", settings.market_provider, MARKET_PROVIDERS),
        ("default price series", settings.default_period, PRICE_PERIOD_CODES),
    )
    for name, value, allowed in choices:
        if value not in allowed:
            raise ValidationError(f"{name} must be one of: {', '.join(map(str, allowed))}")
    if settings.risk_view not in (None, "single", "composition"):
        raise ValidationError("risk view must be one of: single, composition")
    if not MIN_LIVE_REFRESH_MINUTES <= settings.live_refresh_minutes <= MAX_LIVE_REFRESH_MINUTES:
        raise ValidationError(
            f"live refresh rate must be between {MIN_LIVE_REFRESH_MINUTES} "
            f"and {MAX_LIVE_REFRESH_MINUTES} minutes"
        )
