from __future__ import annotations

import pytest

from equicast._db import Database, UserRepository, UserRow
from equicast._db import _users as module
from equicast._db._users import _PASSWORD_HISTORY, _user_row
from equicast._db.models import AccountTable, UserTable
from equicast.errors import UserExistsError

SALT, HASH = b"s" * 16, b"h" * 64


@pytest.fixture
def repo(database: Database) -> UserRepository:
    return UserRepository(database)


def test_a_row_is_a_named_tuple_with_these_fields() -> None:
    assert UserRow._fields == (
        "id",
        "username",
        "salt",
        "password_hash",
        "first_name",
        "last_name",
        "picture",
        "picture_type",
        "currency",
        "transaction_type",
        "tax_residency",
        "income_tax_band",
        "news_days",
        "market_provider",
        "live_refresh_minutes",
        "default_period",
        "guid",
        "screener_show_all",
        "risk_view",
        "page_size",
        "holding_card_style",
        "dashboard_accounts_sort",
        "dashboard_goals_sort",
    )


def test_the_password_history_keeps_three() -> None:
    assert _PASSWORD_HISTORY == 3


# --- the list helpers ---------------------------------------------------------------------------


def test_an_empty_database_has_no_users(repo: UserRepository) -> None:
    assert repo.any() is False
    assert repo.usernames() == []
    assert repo.profiles() == []


def test_any_is_true_once_there_is_a_user(repo: UserRepository) -> None:
    repo.add("alice", SALT, HASH)
    assert repo.any() is True


def test_usernames_and_profiles_are_oldest_first(repo: UserRepository) -> None:
    for name in ("carol", "alice", "bob"):
        repo.add(name, SALT, HASH)
    assert repo.usernames() == ["carol", "alice", "bob"]
    assert [name for name, _, _ in repo.profiles()] == ["carol", "alice", "bob"]


def test_profiles_carry_the_picture(repo: UserRepository) -> None:
    user_id = repo.add("alice", SALT, HASH)
    repo.update_profile(user_id, "alice", "", "", b"png", "image/png")
    assert repo.profiles() == [("alice", b"png", "image/png")]


# --- add and find -------------------------------------------------------------------------------


def test_add_returns_the_new_id(repo: UserRepository) -> None:
    first, second = repo.add("alice", SALT, HASH), repo.add("bob", SALT, HASH)
    assert isinstance(first, int)
    assert first != second


def test_a_new_user_has_the_default_preferences(repo: UserRepository) -> None:
    row = repo.find_by_id(repo.add("alice", SALT, HASH))
    assert row == UserRow(row.id, "alice", SALT, HASH, guid=row.guid)  # type: ignore[union-attr]
    assert row.guid


def test_add_refuses_a_taken_username(repo: UserRepository) -> None:
    repo.add("alice", SALT, HASH)
    with pytest.raises(UserExistsError, match="already taken"):
        repo.add("alice", SALT, HASH)
    assert repo.usernames() == ["alice"]


@pytest.mark.parametrize("name", ["ALICE", "Alice", "aLiCe"])
def test_usernames_are_unique_regardless_of_case(repo: UserRepository, name: str) -> None:
    repo.add("alice", SALT, HASH)
    with pytest.raises(UserExistsError):
        repo.add(name, SALT, HASH)


def test_a_failed_add_leaves_the_repository_usable(repo: UserRepository) -> None:
    repo.add("alice", SALT, HASH)
    with pytest.raises(UserExistsError):
        repo.add("alice", SALT, HASH)
    repo.add("bob", SALT, HASH)
    assert repo.usernames() == ["alice", "bob"]


def test_find_matches_the_username_regardless_of_case(repo: UserRepository) -> None:
    user_id = repo.add("Alice", SALT, HASH)
    for name in ("Alice", "alice", "ALICE"):
        found = repo.find(name)
        assert found is not None
        assert found.id == user_id
    assert found is not None
    assert found.username == "Alice"


def test_find_does_not_trim(repo: UserRepository) -> None:
    repo.add("alice", SALT, HASH)
    assert repo.find(" alice") is None
    assert repo.find("nobody") is None


def test_find_by_id(repo: UserRepository) -> None:
    user_id = repo.add("alice", SALT, HASH)
    assert repo.find_by_id(user_id) == repo.find("alice")
    assert repo.find_by_id(9999) is None


def test_the_salt_and_hash_are_stored_as_bytes(repo: UserRepository) -> None:
    row = repo.find_by_id(repo.add("alice", SALT, HASH))
    assert row is not None
    assert (row.salt, row.password_hash) == (SALT, HASH)
    assert isinstance(row.salt, bytes)


# --- delete -------------------------------------------------------------------------------------


def test_delete_reports_whether_a_user_existed(repo: UserRepository) -> None:
    user_id = repo.add("alice", SALT, HASH)
    assert repo.delete(9999) is False
    assert repo.delete(user_id) is True
    assert repo.delete(user_id) is False
    assert repo.find_by_id(user_id) is None


def test_delete_leaves_the_other_users(repo: UserRepository) -> None:
    gone, keep = repo.add("alice", SALT, HASH), repo.add("bob", SALT, HASH)
    repo.delete(gone)
    assert repo.usernames() == ["bob"]
    assert repo.find_by_id(keep) is not None


def test_delete_removes_the_users_accounts_history_and_answers(
    repo: UserRepository, database: Database
) -> None:
    gone, keep = repo.add("alice", SALT, HASH), repo.add("bob", SALT, HASH)
    for user_id in (gone, keep):
        repo.set_recovery_answers(user_id, [(0, SALT, HASH)])
        repo.set_password(user_id, b"n" * 16, b"m" * 64)
        with database.session() as session:
            session.add(AccountTable(user_id=user_id, name="ISA", account_type="ISA"))
            session.commit()
    repo.delete(gone)
    assert repo.recovery_answers(gone) == []
    assert repo.password_history(gone) == []
    assert len(repo.recovery_answers(keep)) == 1
    assert len(repo.password_history(keep)) == 1
    with database.session() as session:
        assert [a.user_id for a in session.query(AccountTable)] == [keep]


# --- recovery answers ---------------------------------------------------------------------------


def test_no_answers_by_default(repo: UserRepository) -> None:
    assert repo.recovery_answers(repo.add("alice", SALT, HASH)) == []


def test_answers_come_back_in_question_set_order(repo: UserRepository) -> None:
    user_id = repo.add("alice", SALT, HASH)
    answers = [(2, b"a" * 16, b"1" * 64), (0, b"b" * 16, b"2" * 64), (4, b"c" * 16, b"3" * 64)]
    repo.set_recovery_answers(user_id, answers)
    assert repo.recovery_answers(user_id) == answers


def test_setting_answers_replaces_the_earlier_ones(repo: UserRepository) -> None:
    user_id = repo.add("alice", SALT, HASH)
    repo.set_recovery_answers(user_id, [(0, SALT, HASH), (1, SALT, HASH), (2, SALT, HASH)])
    repo.set_recovery_answers(user_id, [(4, b"x" * 16, b"y" * 64)])
    assert repo.recovery_answers(user_id) == [(4, b"x" * 16, b"y" * 64)]


def test_setting_no_answers_clears_them(repo: UserRepository) -> None:
    user_id = repo.add("alice", SALT, HASH)
    repo.set_recovery_answers(user_id, [(0, SALT, HASH)])
    repo.set_recovery_answers(user_id, [])
    assert repo.recovery_answers(user_id) == []


def test_answers_belong_to_one_user(repo: UserRepository) -> None:
    alice, bob = repo.add("alice", SALT, HASH), repo.add("bob", SALT, HASH)
    repo.set_recovery_answers(alice, [(1, SALT, HASH)])
    assert repo.recovery_answers(bob) == []


# --- passwords ----------------------------------------------------------------------------------


def test_set_password_replaces_the_credentials(repo: UserRepository) -> None:
    user_id = repo.add("alice", SALT, HASH)
    assert repo.set_password(user_id, b"n" * 16, b"m" * 64) is True
    row = repo.find_by_id(user_id)
    assert row is not None
    assert (row.salt, row.password_hash) == (b"n" * 16, b"m" * 64)


def test_set_password_for_an_unknown_user(repo: UserRepository) -> None:
    assert repo.set_password(9999, SALT, HASH) is False


def test_the_replaced_password_goes_into_the_history_newest_first(repo: UserRepository) -> None:
    user_id = repo.add("alice", b"0" * 16, b"0" * 64)
    assert repo.password_history(user_id) == []
    repo.set_password(user_id, b"1" * 16, b"1" * 64)
    repo.set_password(user_id, b"2" * 16, b"2" * 64)
    assert repo.password_history(user_id) == [(b"1" * 16, b"1" * 64), (b"0" * 16, b"0" * 64)]


def test_only_the_last_three_replaced_passwords_are_kept(repo: UserRepository) -> None:
    user_id = repo.add("alice", b"0" * 16, b"0" * 64)
    for number in "12345":
        repo.set_password(user_id, number.encode() * 16, number.encode() * 64)
    assert repo.password_history(user_id) == [
        (b"4" * 16, b"4" * 64),
        (b"3" * 16, b"3" * 64),
        (b"2" * 16, b"2" * 64),
    ]


def test_the_number_kept_can_be_changed(repo: UserRepository) -> None:
    user_id = repo.add("alice", b"0" * 16, b"0" * 64)
    for number in "123":
        repo.set_password(user_id, number.encode() * 16, number.encode() * 64, keep=1)
    assert repo.password_history(user_id) == [(b"2" * 16, b"2" * 64)]


def test_the_history_is_per_user(repo: UserRepository) -> None:
    alice, bob = repo.add("alice", SALT, HASH), repo.add("bob", SALT, HASH)
    for number in "1234":
        repo.set_password(alice, number.encode() * 16, number.encode() * 64)
    repo.set_password(bob, b"z" * 16, b"z" * 64)
    assert len(repo.password_history(alice)) == 3
    assert repo.password_history(bob) == [(SALT, HASH)]


# --- profile ------------------------------------------------------------------------------------


def test_update_profile_overwrites_the_fields(repo: UserRepository) -> None:
    user_id = repo.add("alice", SALT, HASH)
    row = repo.update_profile(user_id, "alice2", "Alice", "Smith", b"png", "image/png")
    assert row is not None
    assert (row.username, row.first_name, row.last_name) == ("alice2", "Alice", "Smith")
    assert (row.picture, row.picture_type) == (b"png", "image/png")
    assert repo.find_by_id(user_id) == row


def test_update_profile_can_clear_the_picture(repo: UserRepository) -> None:
    user_id = repo.add("alice", SALT, HASH)
    repo.update_profile(user_id, "alice", "", "", b"png", "image/png")
    row = repo.update_profile(user_id, "alice", "", "", None, None)
    assert row is not None
    assert (row.picture, row.picture_type) == (None, None)


def test_update_profile_keeps_the_credentials(repo: UserRepository) -> None:
    user_id = repo.add("alice", SALT, HASH)
    row = repo.update_profile(user_id, "alice", "A", "B", None, None)
    assert row is not None
    assert (row.salt, row.password_hash) == (SALT, HASH)


def test_update_profile_for_an_unknown_user(repo: UserRepository) -> None:
    assert repo.update_profile(9999, "x", "", "", None, None) is None


def test_update_profile_refuses_a_name_used_by_another_user(repo: UserRepository) -> None:
    repo.add("alice", SALT, HASH)
    bob = repo.add("bob", SALT, HASH)
    with pytest.raises(UserExistsError):
        repo.update_profile(bob, "ALICE", "", "", None, None)
    found = repo.find_by_id(bob)
    assert found is not None
    assert found.username == "bob"


def test_update_profile_may_keep_the_same_name_in_another_case(repo: UserRepository) -> None:
    user_id = repo.add("alice", SALT, HASH)
    row = repo.update_profile(user_id, "Alice", "", "", None, None)
    assert row is not None
    assert row.username == "Alice"


# --- user_row -----------------------------------------------------------------------------------


def test_user_row_copies_a_table_object() -> None:
    table = UserTable(
        id=7,
        username="alice",
        salt=SALT,
        password_hash=HASH,
        first_name="A",
        last_name="B",
        picture=b"p",
        picture_type="image/png",
        currency="USD",
        transaction_type="per_transaction",
        tax_residency="UK",
        income_tax_band="higher",
        news_days=7,
        market_provider="yahoo_finance",
        live_refresh_minutes=15,
        default_period="1Y",
        guid="g-7",
        screener_show_all=True,
        risk_view="average",
        page_size=50,
        holding_card_style="slim",
        dashboard_accounts_sort="profit",
        dashboard_goals_sort="progress",
    )
    assert _user_row(table) == UserRow(
        7,
        "alice",
        SALT,
        HASH,
        "A",
        "B",
        b"p",
        "image/png",
        "USD",
        "per_transaction",
        "UK",
        "higher",
        7,
        "yahoo_finance",
        15,
        "1Y",
        "g-7",
        True,
        "average",
        50,
        "slim",
        "profit",
        "progress",
    )
    assert module._user_row is _user_row


def test_the_id_of_a_guid_is_found_or_none(repo: UserRepository) -> None:
    user_id = repo.add("alice", SALT, HASH)
    guid = repo.guid_of(user_id)

    assert guid is not None
    assert repo.id_of_guid(guid) == user_id
    assert repo.id_of_guid("nobody") is None
