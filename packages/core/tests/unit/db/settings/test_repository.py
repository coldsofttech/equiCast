from __future__ import annotations

import pytest

from equicast import _db as db
from equicast._db import Database, SettingsRepository, UserRepository
from equicast._db import settings as package
from equicast._db.settings import _repository as repository
from equicast.models.settings import GeneralSettings, MarketSettings

CHANGED_GENERAL = GeneralSettings("USD", "per_transaction", "UK", "higher")
CHANGED_MARKET = MarketSettings("yahoo_finance", 7, "1Y", 15)


@pytest.fixture
def users(database: Database) -> UserRepository:
    return UserRepository(database)


@pytest.fixture
def repo(database: Database) -> SettingsRepository:
    return SettingsRepository(database)


def test_the_repository_is_exported() -> None:
    assert package.SettingsRepository is SettingsRepository
    assert package.__all__ == ["SettingsRepository"]
    assert db.SettingsRepository is repository.SettingsRepository


def test_update_returns_the_updated_row(users: UserRepository, repo: SettingsRepository) -> None:
    user_id = users.add("alice", b"s" * 16, b"h" * 64)
    row = repo.update(user_id, CHANGED_GENERAL, CHANGED_MARKET)
    assert row is not None
    assert (row.currency, row.transaction_type, row.tax_residency) == (
        "USD",
        "per_transaction",
        "UK",
    )
    assert (row.income_tax_band, row.market_provider, row.news_days) == (
        "higher",
        "yahoo_finance",
        7,
    )
    assert (row.default_period, row.live_refresh_minutes) == ("1Y", 15)


def test_the_changes_are_stored(users: UserRepository, repo: SettingsRepository) -> None:
    user_id = users.add("alice", b"s" * 16, b"h" * 64)
    row = repo.update(user_id, CHANGED_GENERAL, CHANGED_MARKET)
    assert users.find_by_id(user_id) == row


def test_the_general_and_market_settings_are_written_together(
    users: UserRepository, repo: SettingsRepository
) -> None:
    user_id = users.add("alice", b"s" * 16, b"h" * 64)
    repo.update(user_id, CHANGED_GENERAL, CHANGED_MARKET)
    again = repo.update(user_id, GeneralSettings(), MarketSettings())
    assert again is not None
    assert (again.currency, again.news_days, again.live_refresh_minutes) == ("GBP", 30, 5)


def test_an_unknown_user_gives_none(repo: SettingsRepository) -> None:
    assert repo.update(9999, CHANGED_GENERAL, CHANGED_MARKET) is None


def test_only_that_user_changes(users: UserRepository, repo: SettingsRepository) -> None:
    alice, bob = users.add("alice", b"s" * 16, b"h" * 64), users.add("bob", b"s" * 16, b"h" * 64)
    repo.update(alice, CHANGED_GENERAL, CHANGED_MARKET)
    other = users.find_by_id(bob)
    assert other is not None
    assert (other.currency, other.news_days) == ("GBP", 30)


def test_the_profile_and_credentials_are_kept(
    users: UserRepository, repo: SettingsRepository
) -> None:
    user_id = users.add("alice", b"s" * 16, b"h" * 64)
    users.update_profile(user_id, "alice", "Alice", "Smith", b"png", "image/png")
    row = repo.update(user_id, CHANGED_GENERAL, CHANGED_MARKET)
    assert row is not None
    assert (row.username, row.first_name, row.picture) == ("alice", "Alice", b"png")
    assert (row.salt, row.password_hash) == (b"s" * 16, b"h" * 64)


def test_the_repository_does_not_validate(users: UserRepository, repo: SettingsRepository) -> None:
    user_id = users.add("alice", b"s" * 16, b"h" * 64)
    row = repo.update(user_id, GeneralSettings(currency="XXX"), MarketSettings(news_days=999))
    assert row is not None
    assert (row.currency, row.news_days) == ("XXX", 999)
