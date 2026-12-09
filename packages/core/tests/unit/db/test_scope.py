from __future__ import annotations

import pytest

from equicast._db import Database, ScopeRepository, ScopeRow, UserRepository
from equicast._db.models import ScopeRuleTable

SALT, HASH = b"s" * 16, b"h" * 64


@pytest.fixture
def repo(database: Database) -> ScopeRepository:
    return ScopeRepository(database)


@pytest.fixture
def user_id(database: Database) -> int:
    return UserRepository(database).add("alice", SALT, HASH)


def test_a_row_is_a_named_tuple_with_these_fields() -> None:
    assert ScopeRow._fields == ("everything", "limit", "growth_years", "rules")


def test_a_user_who_never_saved_a_scope_has_none(repo: ScopeRepository, user_id: int) -> None:
    assert repo.get(user_id) is None


def test_an_unknown_user_has_none(repo: ScopeRepository) -> None:
    assert repo.get(999) is None


def test_a_saved_scope_comes_back_with_its_rules_in_order(
    repo: ScopeRepository, user_id: int
) -> None:
    saved = ScopeRow(False, 3000, 5, (("region", ("gb", "us")), ("tickers", ("AAPL",))))

    assert repo.set(user_id, saved) is True

    assert repo.get(user_id) == saved


def test_saving_again_replaces_the_rules(repo: ScopeRepository, user_id: int) -> None:
    repo.set(user_id, ScopeRow(False, None, 1, (("type", ("ETF",)), ("region", ("us",)))))
    repo.set(user_id, ScopeRow(True, None, 1, ()))

    assert repo.get(user_id) == ScopeRow(True, None, 1, ())


def test_a_scope_with_no_rules_is_still_saved(repo: ScopeRepository, user_id: int) -> None:
    repo.set(user_id, ScopeRow(False, None, 1, ()))

    assert repo.get(user_id) == ScopeRow(False, None, 1, ())


def test_each_user_has_their_own_scope(database: Database, repo: ScopeRepository) -> None:
    users = UserRepository(database)
    first, second = users.add("a", SALT, HASH), users.add("b", SALT, HASH)

    repo.set(first, ScopeRow(False, None, 1, (("region", ("us",)),)))

    assert repo.get(second) is None


def test_saving_for_an_unknown_user_changes_nothing(
    database: Database, repo: ScopeRepository
) -> None:
    assert repo.set(999, ScopeRow(True, None, 1, (("region", ("us",)),))) is False

    with database.session() as session:
        assert session.query(ScopeRuleTable).count() == 0


def test_deleting_a_user_deletes_their_scope(
    database: Database, repo: ScopeRepository, user_id: int
) -> None:
    repo.set(user_id, ScopeRow(False, None, 1, (("region", ("us",)),)))

    UserRepository(database).delete(user_id)

    with database.session() as session:
        assert session.query(ScopeRuleTable).count() == 0
