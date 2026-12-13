from __future__ import annotations

import dataclasses

import pytest

from equicast._config import _choices as choices
from equicast._config._choices import (
    MARKET_PROVIDERS,
    MAX_LIVE_REFRESH_MINUTES,
    MIN_LIVE_REFRESH_MINUTES,
    NEWS_DAY_VALUES,
    NEWS_DAYS,
    PRICE_PERIOD_CODES,
    PRICE_PERIODS,
    _validate_market,
)
from equicast.errors import ValidationError
from equicast.market.providers import Provider
from equicast.models.settings import Choice, MarketSettings, NewsWindow

# --- the catalogue ------------------------------------------------------------------------------


def test_news_days() -> None:
    assert NEWS_DAY_VALUES == (7, 14, 30, 60, 90)
    assert NEWS_DAYS[0] == NewsWindow(7, "Last 7 days")
    assert all(isinstance(item, NewsWindow) for item in NEWS_DAYS)
    assert list(NEWS_DAY_VALUES) == sorted(NEWS_DAY_VALUES)


def test_price_periods() -> None:
    assert PRICE_PERIOD_CODES == (
        "1D",
        "1W",
        "1M",
        "3M",
        "6M",
        "YTD",
        "1Y",
        "2Y",
        "3Y",
        "5Y",
        "10Y",
        "MAX",
    )
    assert PRICE_PERIODS[0] == Choice("1D", "1D")
    assert len(set(PRICE_PERIOD_CODES)) == len(PRICE_PERIOD_CODES)


def test_the_live_refresh_limits() -> None:
    assert (MIN_LIVE_REFRESH_MINUTES, MAX_LIVE_REFRESH_MINUTES) == (1, 60)


def test_the_market_providers_are_the_known_vendors() -> None:
    assert tuple(provider.value for provider in Provider) == MARKET_PROVIDERS
    assert MARKET_PROVIDERS == ("yahoo_finance",)


def test_the_defaults_of_the_model_are_all_valid_choices() -> None:
    defaults = MarketSettings()
    assert defaults.market_provider in MARKET_PROVIDERS
    assert defaults.news_days in NEWS_DAY_VALUES
    assert defaults.default_period in PRICE_PERIOD_CODES
    assert MIN_LIVE_REFRESH_MINUTES <= defaults.live_refresh_minutes <= MAX_LIVE_REFRESH_MINUTES


# --- validate_market ----------------------------------------------------------------------------


def test_the_defaults_are_valid() -> None:
    _validate_market(MarketSettings())


@pytest.mark.parametrize("days", NEWS_DAY_VALUES)
def test_every_news_window_is_valid(days: int) -> None:
    _validate_market(MarketSettings(news_days=days))


@pytest.mark.parametrize("period", PRICE_PERIOD_CODES)
def test_every_price_period_is_valid(period: str) -> None:
    _validate_market(MarketSettings(default_period=period))


@pytest.mark.parametrize("provider", MARKET_PROVIDERS)
def test_every_provider_is_valid(provider: str) -> None:
    _validate_market(MarketSettings(market_provider=provider))


@pytest.mark.parametrize("minutes", [MIN_LIVE_REFRESH_MINUTES, 5, MAX_LIVE_REFRESH_MINUTES])
def test_refresh_rates_inside_the_range_are_valid(minutes: int) -> None:
    _validate_market(MarketSettings(live_refresh_minutes=minutes))


@pytest.mark.parametrize(
    ("field", "value", "label"),
    [
        ("news_days", 0, "news days"),
        ("news_days", 1, "news days"),
        ("news_days", 365, "news days"),
        ("news_days", -7, "news days"),
        ("market_provider", "bloomberg", "market provider"),
        ("market_provider", "Yahoo_Finance", "market provider"),
        ("market_provider", "", "market provider"),
        ("default_period", "5D", "default price series"),
        ("default_period", "max", "default price series"),
        ("default_period", "", "default price series"),
    ],
)
def test_a_value_outside_the_choices_is_refused(field: str, value: object, label: str) -> None:
    settings = dataclasses.replace(MarketSettings(), **{field: value})  # type: ignore[arg-type]
    with pytest.raises(ValidationError, match=f"{label} must be one of: "):
        _validate_market(settings)


def test_the_error_lists_the_allowed_values() -> None:
    with pytest.raises(ValidationError) as caught:
        _validate_market(MarketSettings(news_days=5))
    assert str(caught.value) == "news days must be one of: 7, 14, 30, 60, 90"
    with pytest.raises(ValidationError) as caught:
        _validate_market(MarketSettings(market_provider="x"))
    assert str(caught.value) == "market provider must be one of: yahoo_finance"


@pytest.mark.parametrize(
    "minutes", [MIN_LIVE_REFRESH_MINUTES - 1, 0, -5, MAX_LIVE_REFRESH_MINUTES + 1, 1000]
)
def test_a_refresh_rate_outside_the_range_is_refused(minutes: int) -> None:
    with pytest.raises(ValidationError, match="live refresh rate must be between 1 and 60 minutes"):
        _validate_market(MarketSettings(live_refresh_minutes=minutes))


def test_choices_are_checked_before_the_refresh_rate() -> None:
    with pytest.raises(ValidationError, match="news days"):
        _validate_market(MarketSettings(news_days=5, live_refresh_minutes=0))


def test_the_first_bad_choice_is_reported() -> None:
    settings = MarketSettings(news_days=5, market_provider="x", default_period="x")
    with pytest.raises(ValidationError, match="news days"):
        _validate_market(settings)


def test_validate_returns_nothing() -> None:
    assert _validate_market(MarketSettings()) is None  # type: ignore[func-returns-value]


def test_settings_are_immutable() -> None:
    with pytest.raises(dataclasses.FrozenInstanceError):
        MarketSettings().news_days = 7  # type: ignore[misc]


def test_the_module_exposes_the_validator() -> None:
    assert choices._validate_market is _validate_market
