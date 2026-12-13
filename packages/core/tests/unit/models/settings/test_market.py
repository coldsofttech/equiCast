from __future__ import annotations

import dataclasses

import pytest

from equicast.models import MarketSettings
from equicast.models import settings as settings_models
from equicast.models.settings import NewsWindow


def test_a_news_window() -> None:
    window = NewsWindow(7, "Last 7 days")
    assert (window.days, window.name) == (7, "Last 7 days")


def test_a_news_window_needs_both_fields() -> None:
    with pytest.raises(TypeError):
        NewsWindow(7)  # type: ignore[call-arg]


def test_field_names_in_order() -> None:
    assert [f.name for f in dataclasses.fields(NewsWindow)] == ["days", "name"]
    assert [f.name for f in dataclasses.fields(MarketSettings)] == [
        "market_provider",
        "news_days",
        "default_period",
        "live_refresh_minutes",
        "screener_show_all",
        "risk_view",
    ]


def test_the_market_defaults() -> None:
    settings = MarketSettings()
    assert settings.market_provider == "yahoo_finance"
    assert settings.news_days == 30
    assert settings.default_period == "MAX"
    assert settings.live_refresh_minutes == 5
    assert settings.screener_show_all is None


def test_the_market_settings_can_be_set_positionally() -> None:
    settings = MarketSettings("yahoo_finance", 7, "1Y", 15)
    assert (settings.news_days, settings.default_period, settings.live_refresh_minutes) == (
        7,
        "1Y",
        15,
    )


def test_the_market_settings_can_be_set_by_keyword() -> None:
    assert MarketSettings(live_refresh_minutes=10).live_refresh_minutes == 10


@pytest.mark.parametrize("instance", [NewsWindow(7, "Last 7 days"), MarketSettings()])
def test_they_are_frozen_hashable_and_comparable(instance: object) -> None:
    field = dataclasses.fields(instance)[0].name  # type: ignore[arg-type]
    with pytest.raises(dataclasses.FrozenInstanceError):
        setattr(instance, field, 1)
    assert instance == dataclasses.replace(instance)  # type: ignore[type-var]
    assert hash(instance) == hash(dataclasses.replace(instance))  # type: ignore[type-var]


def test_different_settings_are_not_equal() -> None:
    assert MarketSettings() != MarketSettings(news_days=7)
    assert NewsWindow(7, "a") != NewsWindow(14, "a")


def test_they_are_exported() -> None:
    assert settings_models.MarketSettings is MarketSettings
    assert settings_models.NewsWindow is NewsWindow
