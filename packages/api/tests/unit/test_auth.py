import dataclasses
import logging
import secrets

import pytest
from fastapi import HTTPException
from pydantic import SecretStr

from equicast_api import _auth as auth
from equicast_api._auth import Principal, authenticate, embedded_principal
from equicast_api._config import AuthMode, Settings


def settings(mode: AuthMode = AuthMode.API_KEY, *keys: str) -> Settings:
    return Settings(_env_file=None, auth_mode=mode, api_keys=[SecretStr(k) for k in keys])  # type: ignore[call-arg]


# --- Principal ----------------------------------------------------------------------------------


def test_a_principal_holds_a_subject_and_a_method() -> None:
    principal = Principal("alice", "api_key")
    assert (principal.subject, principal.method) == ("alice", "api_key")


def test_a_principal_is_frozen_and_comparable() -> None:
    principal = Principal("alice", "api_key")
    with pytest.raises(dataclasses.FrozenInstanceError):
        principal.subject = "bob"  # type: ignore[misc]
    assert principal == Principal("alice", "api_key")
    assert hash(principal) == hash(Principal("alice", "api_key"))


# --- authentication switched off ----------------------------------------------------------------


@pytest.mark.parametrize("key", [None, "", "anything"])
def test_without_authentication_everybody_is_anonymous(key: str | None) -> None:
    assert authenticate(settings(AuthMode.NONE), key) == Principal("anonymous", "none")


def test_anonymous_callers_need_no_configured_keys() -> None:
    assert authenticate(settings(AuthMode.NONE, "s3cret"), None).subject == "anonymous"


# --- API keys -----------------------------------------------------------------------------------


def test_a_valid_key_identifies_the_caller() -> None:
    assert authenticate(settings(AuthMode.API_KEY, "s3cret"), "s3cret") == Principal(
        "api-key", "api_key"
    )


def test_any_of_several_keys_is_accepted() -> None:
    config = settings(AuthMode.API_KEY, "one", "two", "three")
    for key in ("one", "two", "three"):
        assert authenticate(config, key).subject == "api-key"


def test_keys_are_case_sensitive_and_compared_whole() -> None:
    config = settings(AuthMode.API_KEY, "s3cret")
    for wrong in ("S3CRET", "s3cre", "s3cret ", " s3cret", "s3cretx"):
        with pytest.raises(HTTPException):
            authenticate(config, wrong)


@pytest.mark.parametrize("key", [None, "", "wrong"])
def test_a_missing_or_wrong_key_is_401(key: str | None) -> None:
    with pytest.raises(HTTPException) as caught:
        authenticate(settings(AuthMode.API_KEY, "s3cret"), key)
    assert caught.value.status_code == 401
    assert caught.value.detail == "Invalid or missing API key."
    assert caught.value.headers == {"WWW-Authenticate": "ApiKey"}


def test_no_configured_keys_accepts_nothing() -> None:
    with pytest.raises(HTTPException):
        authenticate(settings(AuthMode.API_KEY), "anything")


def test_a_non_ascii_key_is_compared_without_error() -> None:
    assert (
        authenticate(settings(AuthMode.API_KEY, "clé-sécrète"), "clé-sécrète").subject == "api-key"
    )
    with pytest.raises(HTTPException):
        authenticate(settings(AuthMode.API_KEY, "clé-sécrète"), "cle-secrete")


def test_keys_are_compared_in_constant_time(monkeypatch: pytest.MonkeyPatch) -> None:
    calls: list[tuple[bytes, bytes]] = []
    real = secrets.compare_digest

    def spy(a: bytes, b: bytes) -> bool:
        calls.append((a, b))
        return real(a, b)

    monkeypatch.setattr(secrets, "compare_digest", spy)
    authenticate(settings(AuthMode.API_KEY, "s3cret"), "s3cret")
    assert calls == [(b"s3cret", b"s3cret")]


# --- logging ------------------------------------------------------------------------------------


@pytest.mark.parametrize(("key", "word"), [(None, "missing"), ("", "missing"), ("bad", "invalid")])
def test_a_failure_is_logged_without_the_key(
    caplog: pytest.LogCaptureFixture, key: str | None, word: str
) -> None:
    with caplog.at_level(logging.WARNING, logger="equicast.api"), pytest.raises(HTTPException):
        authenticate(settings(AuthMode.API_KEY, "s3cret"), key)
    assert f"authentication failed: {word} API key" in caplog.text
    assert "s3cret" not in caplog.text
    assert "bad" not in caplog.text.replace("authentication failed: invalid API key", "")


def test_a_success_is_not_logged(caplog: pytest.LogCaptureFixture) -> None:
    with caplog.at_level(logging.DEBUG, logger="equicast.api"):
        authenticate(settings(AuthMode.API_KEY, "s3cret"), "s3cret")
    assert caplog.records == []


# --- embedded -----------------------------------------------------------------------------------


def test_the_embedded_principal_is_the_cornea_session() -> None:
    assert embedded_principal() == Principal("cornea-session", "cornea")


def test_the_logger_is_the_api_logger() -> None:
    assert auth.logger.name == "equicast.api"
