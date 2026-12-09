from __future__ import annotations

import hashlib
import hmac
import os

import pytest

from equicast import _security as security
from equicast._security._passwords import (
    MIN_PASSWORD_LENGTH,
    check_password,
    hash_password,
    new_salt,
    verify_password,
)
from equicast.errors import ValidationError

SALT = b"\x01" * 16


def test_the_minimum_length_is_eight() -> None:
    assert MIN_PASSWORD_LENGTH == 8


def test_the_package_exports_the_functions() -> None:
    assert security.hash_password is hash_password
    assert security.verify_password is verify_password
    assert security.check_password is check_password
    assert security.new_salt is new_salt
    assert security.MIN_PASSWORD_LENGTH == MIN_PASSWORD_LENGTH


# --- new_salt -----------------------------------------------------------------------------------


def test_a_salt_is_sixteen_bytes() -> None:
    salt = new_salt()
    assert isinstance(salt, bytes)
    assert len(salt) == 16


def test_salts_are_different_each_time() -> None:
    assert len({new_salt() for _ in range(50)}) == 50


def test_the_salt_comes_from_the_operating_system(monkeypatch: pytest.MonkeyPatch) -> None:
    asked: list[int] = []

    def urandom(n: int) -> bytes:
        asked.append(n)
        return b"\x07" * n

    monkeypatch.setattr(os, "urandom", urandom)
    assert new_salt() == b"\x07" * 16
    assert asked == [16]


# --- hash_password ------------------------------------------------------------------------------


def test_the_hash_is_scrypt_with_the_documented_cost() -> None:
    expected = hashlib.scrypt(b"correct horse", salt=SALT, n=2**14, r=8, p=1)
    assert hash_password("correct horse", SALT) == expected


def test_the_hash_is_sixty_four_bytes() -> None:
    result = hash_password("correct horse", SALT)
    assert isinstance(result, bytes)
    assert len(result) == 64


def test_the_same_password_and_salt_give_the_same_hash() -> None:
    assert hash_password("correct horse", SALT) == hash_password("correct horse", SALT)


def test_a_different_salt_gives_a_different_hash() -> None:
    assert hash_password("correct horse", SALT) != hash_password("correct horse", b"\x02" * 16)


def test_a_different_password_gives_a_different_hash() -> None:
    assert hash_password("correct horse", SALT) != hash_password("correct horsf", SALT)


def test_the_password_is_case_sensitive() -> None:
    assert hash_password("Correct Horse", SALT) != hash_password("correct horse", SALT)


def test_the_hash_does_not_contain_the_password() -> None:
    assert b"correct horse" not in hash_password("correct horse", SALT)


@pytest.mark.parametrize(
    "password", ["", " ", "pässwörd", "密码密码密码密码", "emoji 🔑 key", "x" * 5000]
)
def test_any_text_can_be_hashed(password: str) -> None:
    assert len(hash_password(password, SALT)) > 0


def test_the_password_is_hashed_as_utf_8() -> None:
    expected = hashlib.scrypt("pässwörd".encode(), salt=SALT, n=2**14, r=8, p=1)
    assert hash_password("pässwörd", SALT) == expected


def test_a_salt_of_any_length_works() -> None:
    assert hash_password("correct horse", b"") != hash_password("correct horse", b"s")


# --- verify_password ----------------------------------------------------------------------------


def test_the_right_password_verifies() -> None:
    salt = new_salt()
    assert verify_password("correct horse", salt, hash_password("correct horse", salt)) is True


@pytest.mark.parametrize(
    "attempt", ["", "correct hors", "correct horse ", "CORRECT HORSE", "wrong"]
)
def test_a_wrong_password_does_not_verify(attempt: str) -> None:
    stored = hash_password("correct horse", SALT)
    assert verify_password(attempt, SALT, stored) is False


def test_the_wrong_salt_does_not_verify() -> None:
    stored = hash_password("correct horse", SALT)
    assert verify_password("correct horse", b"\x02" * 16, stored) is False


def test_a_truncated_or_empty_hash_does_not_verify() -> None:
    stored = hash_password("correct horse", SALT)
    assert verify_password("correct horse", SALT, stored[:-1]) is False
    assert verify_password("correct horse", SALT, b"") is False


def test_verification_compares_in_constant_time(monkeypatch: pytest.MonkeyPatch) -> None:
    calls: list[tuple[bytes, bytes]] = []
    real = hmac.compare_digest

    def spy(a: bytes, b: bytes) -> bool:
        calls.append((a, b))
        return real(a, b)

    monkeypatch.setattr(hmac, "compare_digest", spy)
    stored = hash_password("correct horse", SALT)
    verify_password("correct horse", SALT, stored)
    assert calls == [(stored, stored)]


def test_verify_returns_a_real_bool() -> None:
    stored = hash_password("correct horse", SALT)
    assert type(verify_password("correct horse", SALT, stored)) is bool
    assert type(verify_password("nope", SALT, stored)) is bool


# --- check_password -----------------------------------------------------------------------------


@pytest.mark.parametrize("password", ["x" * MIN_PASSWORD_LENGTH, "correct horse", "x" * 1000])
def test_a_long_enough_password_is_accepted(password: str) -> None:
    assert check_password(password) is None  # type: ignore[func-returns-value]


@pytest.mark.parametrize("length", [0, 1, MIN_PASSWORD_LENGTH - 1])
def test_a_short_password_is_refused(length: int) -> None:
    with pytest.raises(ValidationError, match="password must be at least 8 characters"):
        check_password("x" * length)


def test_the_length_counts_characters_not_bytes() -> None:
    check_password("é" * MIN_PASSWORD_LENGTH)
    with pytest.raises(ValidationError):
        check_password("é" * (MIN_PASSWORD_LENGTH - 1))


def test_spaces_count_towards_the_length() -> None:
    check_password(" " * MIN_PASSWORD_LENGTH)


def test_the_error_is_a_value_error() -> None:
    with pytest.raises(ValueError, match="at least 8"):
        check_password("short")
