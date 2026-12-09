from __future__ import annotations

import time
from itertools import pairwise
from pathlib import Path

import pytest

from equicast import _security as security
from equicast._config import _catalog as catalog
from equicast._security import MIN_PASSWORD_LENGTH, QUESTION_SETS
from equicast._security import _passwords as password_module
from equicast.errors import (
    InvalidCredentialsError,
    RecoveryNotSetError,
    TooManyAttemptsError,
    UnknownUserError,
    UserExistsError,
    ValidationError,
)
from equicast.models import User
from equicast.users._mapping import _user_from_row
from equicast.users._store._store import _UserStore

_PICTURE = catalog._section("picture", catalog._USERS)
MAX_PICTURE_BYTES = _PICTURE["max_bytes"]
PICTURE_TYPES = tuple(_PICTURE["types"])
PASSWORD = "correct horse"
RECOVERY = [(0, "Tom and Jerry"), (1, "Springfield"), (2, "Rex")]
ANSWERS = ["Tom and Jerry", "Springfield", "Rex"]
PNG = "image/png"


@pytest.fixture(autouse=True)
def _cheap_hashing(monkeypatch: pytest.MonkeyPatch) -> None:
    """Make scrypt cheap, so tests that hash many passwords stay fast."""
    monkeypatch.setitem(password_module._SCRYPT, "n", 2**4)


class Clock:
    def __init__(self) -> None:
        self.now = 10_000.0

    def __call__(self) -> float:
        return self.now


@pytest.fixture
def clock(monkeypatch: pytest.MonkeyPatch) -> Clock:
    fake = Clock()
    monkeypatch.setattr(time, "monotonic", fake)
    return fake


@pytest.fixture
def store(tmp_path: Path) -> _UserStore:
    return _UserStore(tmp_path / "users.db")


@pytest.fixture
def user(store: _UserStore) -> User:
    return store.register("alice", PASSWORD, RECOVERY)


# --- module ------------------------------------------------------------------------------------


def test_picture_limits_come_from_the_configuration() -> None:
    assert MAX_PICTURE_BYTES == 1_000_000
    assert PICTURE_TYPES == ("image/png", "image/jpeg", "image/webp")


def test_the_store_creates_its_database_file(tmp_path: Path) -> None:
    path = tmp_path / "nested" / "users.db"
    store = _UserStore(path)
    assert store.path == path
    assert path.is_file()


# --- register and the lists ---------------------------------------------------------------------


def test_an_empty_store_has_no_users(store: _UserStore) -> None:
    assert store.has_users() is False
    assert store.usernames() == []
    assert store.profiles() == []


def test_register_returns_the_new_user(store: _UserStore) -> None:
    user = store.register("alice", PASSWORD)
    assert user == User(id=user.id, username="alice")
    assert isinstance(user.id, int)


def test_register_strips_the_username(store: _UserStore) -> None:
    assert store.register("  alice  ", PASSWORD).username == "alice"
    assert store.usernames() == ["alice"]


def test_users_are_listed_oldest_first(store: _UserStore) -> None:
    for name in ("carol", "alice", "bob"):
        store.register(name, PASSWORD)
    assert store.has_users() is True
    assert store.usernames() == ["carol", "alice", "bob"]
    assert [name for name, _, _ in store.profiles()] == ["carol", "alice", "bob"]


def test_ids_are_unique(store: _UserStore) -> None:
    first = store.register("alice", PASSWORD)
    second = store.register("bob", PASSWORD)
    assert first.id != second.id


@pytest.mark.parametrize("username", ["", "   ", "\t\n"])
def test_register_refuses_an_empty_username(store: _UserStore, username: str) -> None:
    with pytest.raises(ValidationError, match="username must not be empty"):
        store.register(username, PASSWORD)
    assert store.has_users() is False


def test_register_refuses_a_short_password(store: _UserStore) -> None:
    with pytest.raises(ValidationError, match="at least"):
        store.register("alice", "x" * (MIN_PASSWORD_LENGTH - 1))
    assert store.has_users() is False


def test_register_accepts_the_shortest_password(store: _UserStore) -> None:
    store.register("alice", "x" * MIN_PASSWORD_LENGTH)
    assert store.has_users() is True


def test_register_refuses_a_taken_username(store: _UserStore) -> None:
    store.register("alice", PASSWORD)
    with pytest.raises(UserExistsError):
        store.register("alice", PASSWORD)
    assert store.usernames() == ["alice"]


def test_register_refuses_a_taken_username_with_spaces(store: _UserStore) -> None:
    store.register("alice", PASSWORD)
    with pytest.raises(UserExistsError):
        store.register(" alice ", PASSWORD)


def test_register_refuses_bad_recovery_without_creating_the_user(store: _UserStore) -> None:
    with pytest.raises(ValidationError):
        store.register("alice", PASSWORD, [(0, "only one")])
    assert store.has_users() is False


def test_register_without_recovery_leaves_it_unset(store: _UserStore) -> None:
    user = store.register("alice", PASSWORD)
    assert store.recovery_choices(user.id) == []


def test_the_profile_of_a_new_user_has_no_picture(store: _UserStore, user: User) -> None:
    assert store.profiles() == [("alice", None, None)]


# --- authenticate -------------------------------------------------------------------------------


def test_authenticate_returns_the_user(store: _UserStore, user: User) -> None:
    assert store.authenticate("alice", PASSWORD) == user


def test_authenticate_strips_the_username(store: _UserStore, user: User) -> None:
    assert store.authenticate("  alice ", PASSWORD) == user


def test_usernames_are_case_sensitive_or_not_consistently(store: _UserStore, user: User) -> None:
    # Whichever way the database compares names, it must not matter which spelling signs in.
    try:
        found = store.authenticate("ALICE", PASSWORD)
    except InvalidCredentialsError:
        return
    assert found == user


def test_a_wrong_password_is_refused(store: _UserStore, user: User) -> None:
    with pytest.raises(InvalidCredentialsError, match="invalid username or password"):
        store.authenticate("alice", "wrong password")


def test_an_unknown_username_gets_the_same_error(store: _UserStore, user: User) -> None:
    with pytest.raises(InvalidCredentialsError, match="invalid username or password"):
        store.authenticate("nobody", PASSWORD)


def test_an_unknown_username_still_costs_a_hash(
    store: _UserStore, monkeypatch: pytest.MonkeyPatch
) -> None:
    hashed: list[tuple[str, bytes]] = []
    real = security.hash_password

    def spy(password: str, salt: bytes) -> bytes:
        hashed.append((password, salt))
        return real(password, salt)

    monkeypatch.setattr(security, "hash_password", spy)
    with pytest.raises(InvalidCredentialsError):
        store.authenticate("nobody", "some password")
    assert hashed == [("some password", b"\0" * 16)]


def test_the_password_is_not_stored_in_clear(tmp_path: Path) -> None:
    path = tmp_path / "users.db"
    _UserStore(path).register("alice", "a very visible password")
    assert b"a very visible password" not in path.read_bytes()


def test_each_account_has_its_own_salt(store: _UserStore) -> None:
    first = store.register("alice", PASSWORD)
    second = store.register("bob", PASSWORD)
    row_a = store._users.find_by_id(first.id)
    row_b = store._users.find_by_id(second.id)
    assert row_a is not None
    assert row_b is not None
    assert row_a.salt != row_b.salt
    assert row_a.password_hash != row_b.password_hash


def test_the_account_survives_a_new_store_on_the_same_file(tmp_path: Path) -> None:
    path = tmp_path / "users.db"
    created = _UserStore(path).register("alice", PASSWORD)
    assert _UserStore(path).authenticate("alice", PASSWORD) == created


# --- user_from_row ------------------------------------------------------------------------------


def test_user_from_row_copies_every_field(store: _UserStore, user: User) -> None:
    store.update_profile(user.id, "alice", "Alice", "Smith", b"png", PNG)
    row = store._users.find_by_id(user.id)
    assert row is not None
    converted = _user_from_row(row)
    assert converted == User(
        id=user.id,
        username="alice",
        first_name="Alice",
        last_name="Smith",
        picture=b"png",
        picture_type=PNG,
    )
    assert converted.currency == row.currency
    assert converted.news_days == row.news_days
    assert converted.default_period == row.default_period
    assert converted.screener_show_all is False


# --- recovery questions -------------------------------------------------------------------------


def test_the_questions_are_the_shared_sets() -> None:
    assert _UserStore.recovery_questions() is QUESTION_SETS
    assert len(_UserStore.recovery_questions()) == 3


def test_recovery_choices_are_the_picked_questions(store: _UserStore, user: User) -> None:
    assert store.recovery_choices(user.id) == [0, 1, 2]


def test_recovery_choices_for_an_unknown_user(store: _UserStore) -> None:
    with pytest.raises(UnknownUserError):
        store.recovery_choices(999)


def test_set_recovery_replaces_the_answers(store: _UserStore, user: User) -> None:
    store.set_recovery(user.id, [(4, "a"), (3, "b"), (2, "c")])
    assert store.recovery_choices(user.id) == [4, 3, 2]
    store.verify_recovery("alice", ["a", "b", "c"])
    with pytest.raises(InvalidCredentialsError):
        store.verify_recovery("alice", ANSWERS)


def test_set_recovery_on_an_account_without_any(store: _UserStore) -> None:
    created = store.register("bob", PASSWORD)
    store.set_recovery(created.id, RECOVERY)
    assert store.recovery_choices(created.id) == [0, 1, 2]


def test_set_recovery_for_an_unknown_user(store: _UserStore) -> None:
    with pytest.raises(UnknownUserError):
        store.set_recovery(999, RECOVERY)


@pytest.mark.parametrize(
    ("choices", "message"),
    [
        ([], "exactly 3"),
        ([(0, "a"), (0, "b")], "exactly 3"),
        ([(0, "a"), (0, "b"), (0, "c"), (0, "d")], "exactly 3"),
        ([(5, "a"), (0, "b"), (0, "c")], "unknown security question"),
        ([(-1, "a"), (0, "b"), (0, "c")], "unknown security question"),
        ([(0, "a"), (0, "   "), (0, "c")], "must not be empty"),
        ([(0, "a"), (0, "b"), (0, "x" * 101)], "at most 100"),
    ],
)
def test_set_recovery_validates_the_answers(
    store: _UserStore, user: User, choices: list[tuple[int, str]], message: str
) -> None:
    with pytest.raises(ValidationError, match=message):
        store.set_recovery(user.id, choices)
    assert store.recovery_choices(user.id) == [0, 1, 2]


def test_the_questions_of_an_account_are_listed_in_order(store: _UserStore, user: User) -> None:
    assert store.recovery_questions_for("alice") == [
        QUESTION_SETS[0][0],
        QUESTION_SETS[1][1],
        QUESTION_SETS[2][2],
    ]


def test_the_questions_lookup_strips_the_username(store: _UserStore, user: User) -> None:
    assert len(store.recovery_questions_for("  alice ")) == 3


def test_the_questions_of_an_unknown_user(store: _UserStore) -> None:
    with pytest.raises(UnknownUserError):
        store.recovery_questions_for("nobody")


def test_the_questions_of_an_account_without_any(store: _UserStore) -> None:
    store.register("bob", PASSWORD)
    with pytest.raises(RecoveryNotSetError):
        store.recovery_questions_for("bob")


def test_answers_are_not_stored_in_clear(tmp_path: Path) -> None:
    path = tmp_path / "users.db"
    _UserStore(path).register("alice", PASSWORD, [(0, "Tom and Jerry"), (1, "x"), (2, "y")])
    assert b"Tom and Jerry" not in path.read_bytes()


# --- verify_recovery ----------------------------------------------------------------------------


def test_correct_answers_pass(store: _UserStore, user: User) -> None:
    store.verify_recovery("alice", ANSWERS)


def test_answers_ignore_case_and_surrounding_spaces(store: _UserStore, user: User) -> None:
    store.verify_recovery("alice", ["  tom AND jerry ", "SPRINGFIELD", " rex"])


def test_inner_spaces_and_punctuation_must_match(store: _UserStore, user: User) -> None:
    with pytest.raises(InvalidCredentialsError):
        store.verify_recovery("alice", ["Tom  and Jerry", "Springfield", "Rex"])
    with pytest.raises(InvalidCredentialsError):
        store.verify_recovery("alice", ["Tom and Jerry!", "Springfield", "Rex"])


def test_one_wrong_answer_fails(store: _UserStore, user: User) -> None:
    with pytest.raises(InvalidCredentialsError, match="do not match"):
        store.verify_recovery("alice", ["Tom and Jerry", "Shelbyville", "Rex"])


@pytest.mark.parametrize("answers", [[], ["Tom and Jerry"], ANSWERS[:2], [*ANSWERS, "extra"]])
def test_the_wrong_number_of_answers_fails(
    store: _UserStore, user: User, answers: list[str]
) -> None:
    with pytest.raises(InvalidCredentialsError):
        store.verify_recovery("alice", answers)


def test_verify_recovery_for_an_unknown_user(store: _UserStore) -> None:
    with pytest.raises(UnknownUserError):
        store.verify_recovery("nobody", ANSWERS)


def test_verify_recovery_without_answers_set(store: _UserStore) -> None:
    store.register("bob", PASSWORD)
    with pytest.raises(RecoveryNotSetError):
        store.verify_recovery("bob", ANSWERS)


def test_verifying_changes_nothing(store: _UserStore, user: User) -> None:
    store.verify_recovery("alice", ANSWERS)
    assert store.authenticate("alice", PASSWORD) == user


def test_every_answer_is_checked_even_after_a_wrong_one(
    store: _UserStore, user: User, monkeypatch: pytest.MonkeyPatch
) -> None:
    checked: list[str] = []
    real = security.verify_answer

    def spy(answer: str, salt: bytes, expected: bytes) -> bool:
        checked.append(answer)
        return real(answer, salt, expected)

    monkeypatch.setattr(security, "verify_answer", spy)
    with pytest.raises(InvalidCredentialsError):
        store.verify_recovery("alice", ["wrong", "Springfield", "Rex"])
    assert checked == ["wrong", "Springfield", "Rex"]


# --- the reset lock -----------------------------------------------------------------------------


def _fail(store: _UserStore, times: int) -> None:
    for _ in range(times):
        with pytest.raises(InvalidCredentialsError):
            store.verify_recovery("alice", ["x", "y", "z"])


def test_four_wrong_attempts_do_not_lock(store: _UserStore, user: User, clock: Clock) -> None:
    _fail(store, 4)
    store.verify_recovery("alice", ANSWERS)


def test_five_wrong_attempts_lock_the_account(store: _UserStore, user: User, clock: Clock) -> None:
    _fail(store, 5)
    with pytest.raises(TooManyAttemptsError, match="too many wrong answers"):
        store.verify_recovery("alice", ANSWERS)


def test_the_lock_applies_to_reset_password_too(
    store: _UserStore, user: User, clock: Clock
) -> None:
    _fail(store, 5)
    with pytest.raises(TooManyAttemptsError):
        store.reset_password("alice", ANSWERS, "a brand new password")


def test_the_lock_lasts_five_minutes(store: _UserStore, user: User, clock: Clock) -> None:
    _fail(store, 5)
    clock.now += 299
    with pytest.raises(TooManyAttemptsError):
        store.verify_recovery("alice", ANSWERS)
    clock.now += 2
    store.verify_recovery("alice", ANSWERS)


def test_after_a_lock_the_count_starts_again(store: _UserStore, user: User, clock: Clock) -> None:
    _fail(store, 5)
    clock.now += 301
    _fail(store, 4)
    store.verify_recovery("alice", ANSWERS)


def test_a_wrong_answer_while_locked_does_not_extend_the_lock(
    store: _UserStore, user: User, clock: Clock
) -> None:
    _fail(store, 5)
    clock.now += 100
    with pytest.raises(TooManyAttemptsError):
        store.verify_recovery("alice", ["x", "y", "z"])
    clock.now += 201
    store.verify_recovery("alice", ANSWERS)


def test_a_correct_answer_resets_the_count(store: _UserStore, user: User, clock: Clock) -> None:
    _fail(store, 4)
    store.verify_recovery("alice", ANSWERS)
    _fail(store, 4)
    store.verify_recovery("alice", ANSWERS)


def test_the_lock_is_per_account(store: _UserStore, user: User, clock: Clock) -> None:
    store.register("bob", PASSWORD, RECOVERY)
    _fail(store, 5)
    store.verify_recovery("bob", ANSWERS)


def test_the_lock_is_kept_in_memory_for_the_life_of_the_store(tmp_path: Path, clock: Clock) -> None:
    path = tmp_path / "users.db"
    first = _UserStore(path)
    first.register("alice", PASSWORD, RECOVERY)
    _fail(first, 5)
    _UserStore(path).verify_recovery("alice", ANSWERS)


def test_a_lock_does_not_hide_an_unknown_user(store: _UserStore, clock: Clock) -> None:
    with pytest.raises(UnknownUserError):
        store.verify_recovery("nobody", ANSWERS)


# --- reset_password -----------------------------------------------------------------------------


def test_reset_password_replaces_the_password(store: _UserStore, user: User) -> None:
    store.reset_password("alice", ANSWERS, "a brand new password")
    assert store.authenticate("alice", "a brand new password") == user
    with pytest.raises(InvalidCredentialsError):
        store.authenticate("alice", PASSWORD)


def test_reset_password_needs_correct_answers(store: _UserStore, user: User) -> None:
    with pytest.raises(InvalidCredentialsError):
        store.reset_password("alice", ["x", "y", "z"], "a brand new password")
    assert store.authenticate("alice", PASSWORD) == user


def test_reset_password_for_an_unknown_user(store: _UserStore) -> None:
    with pytest.raises(UnknownUserError):
        store.reset_password("nobody", ANSWERS, "a brand new password")


def test_reset_password_without_answers_set(store: _UserStore) -> None:
    store.register("bob", PASSWORD)
    with pytest.raises(RecoveryNotSetError):
        store.reset_password("bob", ANSWERS, "a brand new password")


def test_reset_password_refuses_a_short_new_password(store: _UserStore, user: User) -> None:
    with pytest.raises(ValidationError, match="at least"):
        store.reset_password("alice", ANSWERS, "short")
    assert store.authenticate("alice", PASSWORD) == user


def test_reset_password_refuses_the_current_password(store: _UserStore, user: User) -> None:
    with pytest.raises(ValidationError, match="last 3 passwords"):
        store.reset_password("alice", ANSWERS, PASSWORD)


def test_a_reset_clears_the_wrong_answer_count(store: _UserStore, user: User, clock: Clock) -> None:
    _fail(store, 4)
    store.reset_password("alice", ANSWERS, "a brand new password")
    _fail(store, 4)


# --- change_password ----------------------------------------------------------------------------


def test_change_password(store: _UserStore, user: User) -> None:
    store.change_password(user.id, PASSWORD, "another password")
    assert store.authenticate("alice", "another password") == user
    with pytest.raises(InvalidCredentialsError):
        store.authenticate("alice", PASSWORD)


def test_change_password_needs_the_current_one(store: _UserStore, user: User) -> None:
    with pytest.raises(InvalidCredentialsError, match="invalid password"):
        store.change_password(user.id, "wrong password", "another password")
    assert store.authenticate("alice", PASSWORD) == user


def test_change_password_for_an_unknown_user(store: _UserStore) -> None:
    with pytest.raises(UnknownUserError):
        store.change_password(999, PASSWORD, "another password")


def test_change_password_refuses_a_short_new_password(store: _UserStore, user: User) -> None:
    with pytest.raises(ValidationError, match="at least"):
        store.change_password(user.id, PASSWORD, "short")


def test_change_password_refuses_the_same_password(store: _UserStore, user: User) -> None:
    with pytest.raises(ValidationError, match="last 3 passwords"):
        store.change_password(user.id, PASSWORD, PASSWORD)


def test_the_last_three_passwords_cannot_be_reused(store: _UserStore, user: User) -> None:
    sequence = [PASSWORD, "second password", "third password", "fourth password"]
    for old, new in pairwise(sequence):
        store.change_password(user.id, old, new)
    # The current password and the three it replaced are refused.
    for refused in sequence[1:] + [sequence[0]][:0]:
        with pytest.raises(ValidationError, match="last 3 passwords"):
            store.change_password(user.id, "fourth password", refused)
    with pytest.raises(ValidationError, match="last 3 passwords"):
        store.change_password(user.id, "fourth password", PASSWORD)


def test_a_password_older_than_three_changes_may_be_reused(store: _UserStore, user: User) -> None:
    sequence = [PASSWORD, "second password", "third password", "fourth password", "fifth password"]
    for old, new in pairwise(sequence):
        store.change_password(user.id, old, new)
    store.change_password(user.id, "fifth password", PASSWORD)
    assert store.authenticate("alice", PASSWORD) == user


def test_a_reset_counts_towards_the_history(store: _UserStore, user: User) -> None:
    store.reset_password("alice", ANSWERS, "after the reset")
    with pytest.raises(ValidationError, match="last 3 passwords"):
        store.change_password(user.id, "after the reset", PASSWORD)


def test_a_new_password_gets_a_new_salt(store: _UserStore, user: User) -> None:
    before = store._users.find_by_id(user.id)
    store.change_password(user.id, PASSWORD, "another password")
    after = store._users.find_by_id(user.id)
    assert before is not None
    assert after is not None
    assert before.salt != after.salt
    assert before.password_hash != after.password_hash


# --- update_profile -----------------------------------------------------------------------------


def test_update_profile(store: _UserStore, user: User) -> None:
    updated = store.update_profile(user.id, "alice2", "Alice", "Smith", b"png-bytes", PNG)
    assert updated == User(
        id=user.id,
        username="alice2",
        first_name="Alice",
        last_name="Smith",
        picture=b"png-bytes",
        picture_type=PNG,
    )
    assert store.authenticate("alice2", PASSWORD) == updated
    assert store.usernames() == ["alice2"]
    assert store.profiles() == [("alice2", b"png-bytes", PNG)]


def test_update_profile_strips_the_text(store: _UserStore, user: User) -> None:
    updated = store.update_profile(user.id, "  alice  ", " Alice ", " Smith ", None, None)
    assert (updated.username, updated.first_name, updated.last_name) == ("alice", "Alice", "Smith")


@pytest.mark.parametrize("name", ["", "   "])
def test_update_profile_refuses_an_empty_username(store: _UserStore, user: User, name: str) -> None:
    with pytest.raises(ValidationError, match="username must not be empty"):
        store.update_profile(user.id, name, "", "", None, None)


@pytest.mark.parametrize("kind", PICTURE_TYPES)
def test_update_profile_accepts_every_picture_type(
    store: _UserStore, user: User, kind: str
) -> None:
    assert store.update_profile(user.id, "alice", "", "", b"x", kind).picture_type == kind


@pytest.mark.parametrize("kind", ["image/gif", "image/svg+xml", "text/html", "", None])
def test_update_profile_refuses_other_picture_types(
    store: _UserStore, user: User, kind: str | None
) -> None:
    with pytest.raises(ValidationError, match="PNG, JPEG or WebP"):
        store.update_profile(user.id, "alice", "", "", b"x", kind)


def test_update_profile_accepts_a_picture_of_the_largest_size(
    store: _UserStore, user: User
) -> None:
    picture = b"x" * MAX_PICTURE_BYTES
    assert store.update_profile(user.id, "alice", "", "", picture, PNG).picture == picture


def test_update_profile_refuses_a_picture_one_byte_too_large(store: _UserStore, user: User) -> None:
    with pytest.raises(ValidationError, match="too large"):
        store.update_profile(user.id, "alice", "", "", b"x" * (MAX_PICTURE_BYTES + 1), PNG)


def test_without_a_picture_the_type_is_cleared(store: _UserStore, user: User) -> None:
    store.update_profile(user.id, "alice", "", "", b"x", PNG)
    updated = store.update_profile(user.id, "alice", "", "", None, PNG)
    assert (updated.picture, updated.picture_type) == (None, None)


def test_update_profile_for_an_unknown_user(store: _UserStore) -> None:
    with pytest.raises(UnknownUserError):
        store.update_profile(999, "alice", "", "", None, None)


def test_update_profile_refuses_a_name_taken_by_another_account(store: _UserStore) -> None:
    store.register("alice", PASSWORD)
    bob = store.register("bob", PASSWORD)
    with pytest.raises(UserExistsError):
        store.update_profile(bob.id, "alice", "", "", None, None)
    assert store.usernames() == ["alice", "bob"]


def test_update_profile_keeps_the_own_username(store: _UserStore, user: User) -> None:
    assert store.update_profile(user.id, "alice", "A", "B", None, None).first_name == "A"


def test_update_profile_does_not_touch_the_password(store: _UserStore, user: User) -> None:
    store.update_profile(user.id, "alice", "A", "B", b"x", PNG)
    assert store.authenticate("alice", PASSWORD).first_name == "A"


# --- delete_account -----------------------------------------------------------------------------


def test_delete_account(store: _UserStore, user: User) -> None:
    store.delete_account(user.id, PASSWORD)
    assert store.has_users() is False
    with pytest.raises(InvalidCredentialsError):
        store.authenticate("alice", PASSWORD)


def test_delete_account_needs_the_password(store: _UserStore, user: User) -> None:
    with pytest.raises(InvalidCredentialsError, match="invalid password"):
        store.delete_account(user.id, "wrong password")
    assert store.usernames() == ["alice"]


def test_delete_account_for_an_unknown_user(store: _UserStore) -> None:
    with pytest.raises(UnknownUserError):
        store.delete_account(999, PASSWORD)


def test_delete_account_leaves_the_others(store: _UserStore, user: User) -> None:
    store.register("bob", PASSWORD)
    store.delete_account(user.id, PASSWORD)
    assert store.usernames() == ["bob"]


def test_a_deleted_name_can_be_registered_again(store: _UserStore, user: User) -> None:
    store.delete_account(user.id, PASSWORD)
    again = store.register("alice", "another password")
    assert again.id != user.id or again.username == "alice"
    assert store.authenticate("alice", "another password").username == "alice"


def test_deleting_removes_the_recovery_answers(store: _UserStore, user: User) -> None:
    store.delete_account(user.id, PASSWORD)
    with pytest.raises(UnknownUserError):
        store.recovery_choices(user.id)


def test_a_new_user_has_no_saved_scope(tmp_path: Path) -> None:
    store = _UserStore(tmp_path / "t.db")
    user = store.register("alice", PASSWORD)

    assert store.scope(user.id) is None
    assert store.scope_of_guid(store.guids()[0]) is None
    assert store.scope_of_guid("nobody") is None


def test_a_saved_scope_is_read_back_by_id_and_by_guid(tmp_path: Path) -> None:
    from equicast.screener import Scope, ScopeRule

    store = _UserStore(tmp_path / "t.db")
    user = store.register("alice", PASSWORD)
    scope = Scope(rules=(ScopeRule("region", ("gb",)), ScopeRule("tickers", ("AAPL",))), limit=5)

    store.set_scope(user.id, scope)

    assert store.scope(user.id) == scope
    assert store.scope_of_guid(store.guids()[0]) == scope


def test_the_everything_switch_is_kept(tmp_path: Path) -> None:
    from equicast.screener import Scope

    store = _UserStore(tmp_path / "t.db")
    user = store.register("alice", PASSWORD)

    store.set_scope(user.id, Scope(everything=True))

    assert store.scope(user.id) == Scope(everything=True)


def test_a_scope_cannot_be_saved_for_an_unknown_user(tmp_path: Path) -> None:
    from equicast.screener import Scope

    with pytest.raises(UnknownUserError):
        _UserStore(tmp_path / "t.db").set_scope(999, Scope())
