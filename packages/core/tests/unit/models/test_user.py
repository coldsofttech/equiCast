from __future__ import annotations

import dataclasses

import pytest

from equicast import models
from equicast._config._choices import (
    CURRENCY_CODES,
    INCOME_TAX_BAND_CODES,
    MARKET_PROVIDERS,
    NEWS_DAY_VALUES,
    PRICE_PERIOD_CODES,
    TAX_RESIDENCY_CODES,
    TRANSACTION_TYPE_CODES,
)
from equicast.models import User


def test_only_the_id_and_username_are_required() -> None:
    user = User(1, "alice")
    assert (user.id, user.username) == (1, "alice")


@pytest.mark.parametrize("args", [(), (1,)])
def test_the_first_two_fields_are_required(args: tuple[object, ...]) -> None:
    with pytest.raises(TypeError):
        User(*args)  # type: ignore[arg-type]


def test_the_profile_defaults_are_empty() -> None:
    user = User(1, "alice")
    assert (user.first_name, user.last_name) == ("", "")
    assert (user.picture, user.picture_type) == (None, None)


def test_the_preference_defaults() -> None:
    user = User(1, "alice")
    assert user.currency == "GBP"
    assert user.transaction_type == "average_cost"
    assert user.tax_residency == "UK"
    assert user.income_tax_band == "basic"
    assert user.news_days == 30
    assert user.live_refresh_minutes == 5
    assert user.default_period == "1D"
    assert user.screener_show_all is False
    assert user.market_provider == "yahoo_finance"


def test_every_default_is_a_valid_choice() -> None:
    user = User(1, "alice")
    assert user.currency in CURRENCY_CODES
    assert user.transaction_type in TRANSACTION_TYPE_CODES
    assert user.tax_residency in TAX_RESIDENCY_CODES
    assert user.income_tax_band in INCOME_TAX_BAND_CODES
    assert user.news_days in NEWS_DAY_VALUES
    assert user.default_period in PRICE_PERIOD_CODES
    assert user.market_provider in MARKET_PROVIDERS


def test_the_field_names() -> None:
    assert [f.name for f in dataclasses.fields(User)] == [
        "id",
        "username",
        "first_name",
        "last_name",
        "picture",
        "picture_type",
        "currency",
        "transaction_type",
        "tax_residency",
        "income_tax_band",
        "news_days",
        "live_refresh_minutes",
        "default_period",
        "market_provider",
        "screener_show_all",
        "risk_view",
        "page_size",
        "holding_card_style",
        "dashboard_accounts_sort",
        "dashboard_goals_sort",
    ]


def test_a_profile_can_be_set() -> None:
    user = User(1, "alice", "Alice", "Smith", b"png", "image/png")
    assert (user.first_name, user.last_name) == ("Alice", "Smith")
    assert (user.picture, user.picture_type) == (b"png", "image/png")


def test_preferences_can_be_set_by_keyword() -> None:
    user = User(
        1, "alice", currency="USD", news_days=7, default_period="1Y", live_refresh_minutes=15
    )
    assert (user.currency, user.news_days, user.default_period) == ("USD", 7, "1Y")
    assert user.live_refresh_minutes == 15


def test_it_is_frozen() -> None:
    user = User(1, "alice")
    with pytest.raises(dataclasses.FrozenInstanceError):
        user.username = "bob"  # type: ignore[misc]


def test_equality_and_hash() -> None:
    assert User(1, "alice") == User(1, "alice")
    assert hash(User(1, "alice")) == hash(User(1, "alice"))
    assert User(1, "alice") != User(2, "alice")
    assert User(1, "alice") != User(1, "alice", currency="USD")


def test_replace_makes_a_changed_copy() -> None:
    user = User(1, "alice")
    assert dataclasses.replace(user, currency="EUR").currency == "EUR"
    assert user.currency == "GBP"


def test_it_is_exported_from_the_package() -> None:
    assert models.User is User
    assert "User" in models.__all__


def test_the_package_exports_exactly_the_models() -> None:
    assert sorted(models.__all__) == [
        "Account",
        "AveragePriceRow",
        "CompanyProfile",
        "CorporateAction",
        "Dividend",
        "DividendPayment",
        "EarningsEvent",
        "FundFacts",
        "Fundamentals",
        "GeneralSettings",
        "Goal",
        "GoalContribution",
        "GoalProgress",
        "GoalSource",
        "Holding",
        "ImportInstrument",
        "ImportPreview",
        "ImportResult",
        "Instrument",
        "InstrumentDetails",
        "InstrumentStats",
        "IntradayBar",
        "IntradaySeries",
        "InvalidRow",
        "LedgerEntry",
        "Listing",
        "MarketEvent",
        "MarketSettings",
        "NewsArticle",
        "Officer",
        "ParseResult",
        "Pie",
        "PieHolding",
        "PlannedPosition",
        "Point",
        "PriceBar",
        "PriceRange",
        "Quote",
        "RatingEvent",
        "ResolvedIsin",
        "Scope",
        "ScopeImpact",
        "ScopeOptions",
        "ScopeRule",
        "ScreenFilter",
        "ScreenerPage",
        "ScreenerRow",
        "SectorWeight",
        "Snapshot",
        "SplitEvent",
        "SyncStatus",
        "TickerMappingRow",
        "TradePlan",
        "TradeRow",
        "Transaction",
        "TransactionOriginal",
        "TransactionPage",
        "User",
        "UserProfile",
        "Valuation",
        "Watchlist",
        "WatchlistItem",
        "Weight",
    ]
    assert all(hasattr(models, name) for name in models.__all__)
