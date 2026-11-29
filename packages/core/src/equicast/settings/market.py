"""The market data settings an account can choose from."""

from equicast_market.providers import Provider

from equicast.config import catalog
from equicast.errors import ValidationError
from equicast.models.settings import Choice, MarketSettings, NewsWindow

NEWS_DAYS = catalog.get("news_days", NewsWindow)
NEWS_DAY_VALUES = tuple(item.days for item in NEWS_DAYS)
PRICE_PERIODS = catalog.get("price_periods", Choice)
PRICE_PERIOD_CODES = tuple(item.code for item in PRICE_PERIODS)
_LIVE_REFRESH = catalog.section("live_refresh_minutes")
MIN_LIVE_REFRESH_MINUTES: int = _LIVE_REFRESH["min"]
MAX_LIVE_REFRESH_MINUTES: int = _LIVE_REFRESH["max"]
MARKET_PROVIDERS = tuple(provider.value for provider in Provider)


def validate_market(settings: MarketSettings) -> None:
    """Raise ``ValidationError`` if a value is not one of the supported choices."""
    choices = (
        ("news days", settings.news_days, NEWS_DAY_VALUES),
        ("market provider", settings.market_provider, MARKET_PROVIDERS),
        ("default price series", settings.default_period, PRICE_PERIOD_CODES),
    )
    for name, value, allowed in choices:
        if value not in allowed:
            raise ValidationError(f"{name} must be one of: {', '.join(map(str, allowed))}")
    if not MIN_LIVE_REFRESH_MINUTES <= settings.live_refresh_minutes <= MAX_LIVE_REFRESH_MINUTES:
        raise ValidationError(
            f"live refresh rate must be between {MIN_LIVE_REFRESH_MINUTES} "
            f"and {MAX_LIVE_REFRESH_MINUTES} minutes"
        )
