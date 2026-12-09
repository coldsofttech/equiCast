from __future__ import annotations

import pytest

from equicast._db.models import UserTable
from equicast._db.settings import _general as general
from equicast._db.settings._general import _apply_general
from equicast.models.settings import GeneralSettings


def _user() -> UserTable:
    return UserTable(username="a", salt=b"", password_hash=b"")


def test_every_general_column_is_copied() -> None:
    user = _user()
    _apply_general(user, GeneralSettings("USD", "per_transaction", "UK", "higher"))
    assert (user.currency, user.transaction_type) == ("USD", "per_transaction")
    assert (user.tax_residency, user.income_tax_band) == ("UK", "higher")


def test_nothing_else_is_touched() -> None:
    user = _user()
    user.news_days = 7
    user.first_name = "Alice"
    user.market_provider = "other"
    _apply_general(user, GeneralSettings())
    assert (user.news_days, user.first_name, user.market_provider) == (7, "Alice", "other")


def test_values_are_not_validated_here() -> None:
    user = _user()
    _apply_general(user, GeneralSettings(currency="XXX"))
    assert user.currency == "XXX"


@pytest.mark.parametrize("currency", ["GBP", "USD", "EUR"])
def test_it_overwrites_earlier_values(currency: str) -> None:
    user = _user()
    user.currency = "INR"
    _apply_general(user, GeneralSettings(currency=currency))
    assert user.currency == currency


def test_it_returns_nothing() -> None:
    assert _apply_general(_user(), GeneralSettings()) is None  # type: ignore[func-returns-value]
    assert general._apply_general is _apply_general
