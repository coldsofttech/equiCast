from __future__ import annotations

from equicast._db.models import UserTable
from equicast._db.settings import _market as market
from equicast._db.settings._market import _apply_market
from equicast.models.settings import MarketSettings


def _user() -> UserTable:
    return UserTable(username="a", salt=b"", password_hash=b"")


def test_every_market_column_is_copied() -> None:
    user = _user()
    _apply_market(user, MarketSettings("yahoo_finance", 7, "1Y", 15))
    assert (user.market_provider, user.news_days) == ("yahoo_finance", 7)
    assert (user.default_period, user.live_refresh_minutes) == ("1Y", 15)


def test_the_screener_choice_is_copied_only_when_given() -> None:
    user = _user()
    _apply_market(user, MarketSettings(screener_show_all=True))
    assert user.screener_show_all is True
    _apply_market(user, MarketSettings())
    assert user.screener_show_all is True
    _apply_market(user, MarketSettings(screener_show_all=False))
    assert user.screener_show_all is False


def test_nothing_else_is_touched() -> None:
    user = _user()
    user.currency = "USD"
    user.first_name = "Alice"
    _apply_market(user, MarketSettings())
    assert (user.currency, user.first_name) == ("USD", "Alice")


def test_values_are_not_validated_here() -> None:
    user = _user()
    _apply_market(user, MarketSettings(news_days=999, live_refresh_minutes=0))
    assert (user.news_days, user.live_refresh_minutes) == (999, 0)


def test_it_overwrites_earlier_values() -> None:
    user = _user()
    user.news_days = 90
    _apply_market(user, MarketSettings(news_days=14))
    assert user.news_days == 14


def test_it_returns_nothing() -> None:
    assert _apply_market(_user(), MarketSettings()) is None  # type: ignore[func-returns-value]
    assert market._apply_market is _apply_market
