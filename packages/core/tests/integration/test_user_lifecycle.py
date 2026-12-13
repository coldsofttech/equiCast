"""Signing up, signing in, recovering a password and keeping preferences, end to end."""

from __future__ import annotations

import time
from itertools import pairwise
from pathlib import Path

import pytest

from equicast import (
    GeneralSettings,
    InvalidCredentialsError,
    MarketSettings,
    RecoveryNotSetError,
    TooManyAttemptsError,
    UnknownUserError,
    UserExistsError,
    ValidationError,
)
from equicast.settings._store import _SettingsStore
from equicast.users._store._store import _UserStore

RECOVERY = [(0, "Tom and Jerry"), (1, "Springfield"), (2, "Rex")]
ANSWERS = ["tom and jerry", " SPRINGFIELD ", "Rex"]


def test_sign_up_sign_in_and_out_of_the_database(db_path: Path) -> None:
    store = _UserStore(db_path)
    assert store.has_users() is False
    created = store.register("alice", "correct horse", RECOVERY)

    assert store.has_users() is True
    assert store.authenticate("alice", "correct horse") == created
    assert store.authenticate("  alice ", "correct horse") == created
    with pytest.raises(InvalidCredentialsError):
        store.authenticate("alice", "wrong horse")
    with pytest.raises(InvalidCredentialsError):
        store.authenticate("nobody", "correct horse")
    with pytest.raises(UserExistsError):
        store.register("alice", "another horse")


def test_a_forgotten_password_is_reset_through_the_security_questions(db_path: Path) -> None:
    store = _UserStore(db_path)
    user = store.register("alice", "correct horse", RECOVERY)

    questions = store.recovery_questions_for("alice")
    assert len(questions) == 3
    assert questions[0] == store.recovery_questions()[0][0]
    assert store.recovery_choices(user.id) == [0, 1, 2]

    store.verify_recovery("alice", ANSWERS)
    store.reset_password("alice", ANSWERS, "a brand new horse")

    assert store.authenticate("alice", "a brand new horse") == user
    with pytest.raises(InvalidCredentialsError):
        store.authenticate("alice", "correct horse")


def test_the_reset_is_locked_after_five_wrong_attempts_and_opens_later(
    db_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    now = [time.monotonic()]
    monkeypatch.setattr(time, "monotonic", lambda: now[0])
    store = _UserStore(db_path)
    store.register("alice", "correct horse", RECOVERY)

    for _ in range(5):
        with pytest.raises(InvalidCredentialsError):
            store.reset_password("alice", ["x", "y", "z"], "a brand new horse")
    with pytest.raises(TooManyAttemptsError):
        store.reset_password("alice", ANSWERS, "a brand new horse")

    now[0] += 301
    store.reset_password("alice", ANSWERS, "a brand new horse")
    assert store.authenticate("alice", "a brand new horse").username == "alice"


def test_an_account_without_security_questions_cannot_be_recovered(db_path: Path) -> None:
    store = _UserStore(db_path)
    user = store.register("alice", "correct horse")
    with pytest.raises(RecoveryNotSetError):
        store.recovery_questions_for("alice")
    store.set_recovery(user.id, RECOVERY)
    store.reset_password("alice", ANSWERS, "a brand new horse")


def test_the_last_three_passwords_cannot_be_reused(db_path: Path) -> None:
    store = _UserStore(db_path)
    user = store.register("alice", "first password")
    passwords = ["first password", "second password", "third password", "fourth password"]
    for old, new in pairwise(passwords):
        store.change_password(user.id, old, new)
    for refused in passwords:
        with pytest.raises(ValidationError, match="last 3 passwords"):
            store.change_password(user.id, "fourth password", refused)
    store.change_password(user.id, "fourth password", "fifth password")
    store.change_password(user.id, "fifth password", "first password")  # now old enough


def test_the_profile_and_the_picture_are_kept(db_path: Path) -> None:
    store = _UserStore(db_path)
    user = store.register("alice", "correct horse")
    updated = store.update_profile(user.id, "alice", "Alice", "Smith", b"\x89PNG", "image/png")
    reopened = _UserStore(db_path).authenticate("alice", "correct horse")
    assert reopened == updated
    assert store.profiles() == [("alice", b"\x89PNG", "image/png")]
    with pytest.raises(ValidationError):
        store.update_profile(user.id, "alice", "", "", b"x" * 2_000_000, "image/png")


def test_a_username_can_be_taken_over_only_when_free(db_path: Path) -> None:
    store = _UserStore(db_path)
    store.register("alice", "correct horse")
    bob = store.register("bob", "correct horse")
    with pytest.raises(UserExistsError):
        store.update_profile(bob.id, "ALICE", "", "", None, None)
    assert store.update_profile(bob.id, "robert", "", "", None, None).username == "robert"
    assert store.usernames() == ["alice", "robert"]


def test_preferences_are_saved_per_account_and_reach_the_user(db_path: Path) -> None:
    users, settings = _UserStore(db_path), _SettingsStore(db_path)
    alice = users.register("alice", "correct horse")
    bob = users.register("bob", "correct horse")

    changed = settings.update(
        alice.id,
        GeneralSettings("USD", "per_transaction", "UK", "higher"),
        MarketSettings("yahoo_finance", 7, "1Y", 15),
    )

    assert (changed.currency, changed.income_tax_band, changed.news_days) == ("USD", "higher", 7)
    assert users.authenticate("alice", "correct horse") == changed
    other = users.authenticate("bob", "correct horse")
    assert (other.currency, other.news_days, other.default_period) == ("GBP", 30, "MAX")
    assert other.id == bob.id


def test_bad_preferences_are_refused_and_change_nothing(db_path: Path) -> None:
    users, settings = _UserStore(db_path), _SettingsStore(db_path)
    user = users.register("alice", "correct horse")
    with pytest.raises(ValidationError):
        settings.update(user.id, GeneralSettings(currency="JPY"), MarketSettings())
    with pytest.raises(ValidationError):
        settings.update(user.id, GeneralSettings(), MarketSettings(live_refresh_minutes=0))
    assert users.authenticate("alice", "correct horse") == user
    with pytest.raises(UnknownUserError):
        settings.update(9999, GeneralSettings(), MarketSettings())


def test_deleting_an_account_removes_every_trace_of_the_user(db_path: Path) -> None:
    store = _UserStore(db_path)
    user = store.register("alice", "correct horse", RECOVERY)
    store.change_password(user.id, "correct horse", "another horse")
    with pytest.raises(InvalidCredentialsError):
        store.delete_account(user.id, "wrong horse")
    store.delete_account(user.id, "another horse")

    assert store.has_users() is False
    with pytest.raises(InvalidCredentialsError):
        store.authenticate("alice", "another horse")
    with pytest.raises(UnknownUserError):
        store.recovery_choices(user.id)
    store.register("alice", "correct horse")  # the name is free again


def test_each_user_has_their_own_security_answers(db_path: Path) -> None:
    store = _UserStore(db_path)
    store.register("alice", "correct horse", RECOVERY)
    store.register("bob", "correct horse", [(3, "A book"), (4, "Acme"), (0, "Fido")])
    store.verify_recovery("alice", ANSWERS)
    store.verify_recovery("bob", ["a book", "ACME", "fido"])
    with pytest.raises(InvalidCredentialsError):
        store.verify_recovery("bob", ANSWERS)
