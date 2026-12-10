"""Security questions, verifying answers and resetting a password."""

import logging
import time
from typing import TYPE_CHECKING, Any

import pytest

if TYPE_CHECKING:
    from collections.abc import Callable

    from fastapi.testclient import TestClient


BASE = "/api/v1/auth"


ANSWERS = ["tom and jerry", "SPRINGFIELD", "rex"]


def verify(client: TestClient, answers: list[str], username: str = "alice") -> int:
    return client.post(
        f"{BASE}/recovery/verify", json={"username": username, "answers": answers}
    ).status_code


def reset(client: TestClient, answers: list[str], new: str, username: str = "alice") -> int:
    return client.post(
        f"{BASE}/recovery/reset",
        json={"username": username, "answers": answers, "new_password": new},
    ).status_code


def test_the_questions_come_in_three_sets_of_five(client: TestClient) -> None:
    sets = client.get(f"{BASE}/recovery/questions").json()["sets"]
    assert [len(s) for s in sets] == [5, 5, 5]
    assert sets[0][0].startswith("What was the name of your favourite")


def test_an_account_prompt_lists_its_chosen_questions(
    client: TestClient, make_user: Callable[..., Any]
) -> None:
    make_user()
    sets = client.get(f"{BASE}/recovery/questions").json()["sets"]
    prompt = client.get(f"{BASE}/recovery/alice").json()["questions"]
    assert prompt == [sets[0][0], sets[1][1], sets[2][2]]


def test_the_prompt_of_an_unknown_user_is_404(client: TestClient) -> None:
    assert client.get(f"{BASE}/recovery/nobody").status_code == 404


def test_the_prompt_of_an_account_without_questions_is_404(
    client: TestClient, make_user: Callable[..., Any]
) -> None:
    make_user(recovery=False)
    response = client.get(f"{BASE}/recovery/alice")
    assert response.status_code == 404
    assert "no security questions" in response.json()["detail"]


def test_a_username_that_looks_like_a_route_is_still_a_user_lookup(client: TestClient) -> None:
    assert client.get(f"{BASE}/recovery/verify").status_code in (404, 405)


def test_correct_answers_verify(client: TestClient, make_user: Callable[..., Any]) -> None:
    make_user()
    assert verify(client, ANSWERS) == 204


def test_wrong_answers_are_401_and_logged(
    client: TestClient,
    make_user: Callable[..., Any],
    caplog: pytest.LogCaptureFixture,
) -> None:
    make_user()
    with caplog.at_level(logging.WARNING, logger="equicast.api"):
        assert verify(client, ["x", "y", "z"]) == 401
    assert "password recovery failed: wrong security answers" in caplog.text


def test_verify_for_an_unknown_user_or_without_questions_is_404(
    client: TestClient,
    make_user: Callable[..., Any],
) -> None:
    make_user("bob", recovery=False)
    assert verify(client, ANSWERS, "nobody") == 404
    assert verify(client, ANSWERS, "bob") == 404


@pytest.mark.parametrize(
    "answers", [[], ["a"], ["a", "b"], ["a", "b", "c", "d"], ["a", "b", "x" * 101]]
)
def test_verify_needs_exactly_three_answers_of_sensible_length(
    client: TestClient, answers: list[str]
) -> None:
    assert verify(client, answers) == 422


def test_five_wrong_attempts_lock_the_account_with_429(
    client: TestClient,
    make_user: Callable[..., Any],
    caplog: pytest.LogCaptureFixture,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    make_user()
    now = [time.monotonic()]
    monkeypatch.setattr(time, "monotonic", lambda: now[0])
    for _ in range(5):
        assert verify(client, ["x", "y", "z"]) == 401
    with caplog.at_level(logging.WARNING, logger="equicast.api"):
        assert verify(client, ANSWERS) == 429
    assert "password recovery locked" in caplog.text
    now[0] += 301
    assert verify(client, ANSWERS) == 204


def test_a_reset_replaces_the_password(client: TestClient, make_user: Callable[..., Any]) -> None:
    make_user()
    assert reset(client, ANSWERS, "a brand new horse") == 204
    login = {"username": "alice", "password": "a brand new horse"}
    assert client.post(f"{BASE}/login", json=login).status_code == 200
    old = {"username": "alice", "password": "correct horse"}
    assert client.post(f"{BASE}/login", json=old).status_code == 401


def test_a_reset_with_wrong_answers_is_401(
    client: TestClient, make_user: Callable[..., Any]
) -> None:
    make_user()
    assert reset(client, ["x", "y", "z"], "a brand new horse") == 401


def test_a_reset_for_an_unknown_user_is_404(client: TestClient) -> None:
    assert reset(client, ANSWERS, "a brand new horse", "nobody") == 404


def test_a_short_or_reused_new_password_is_422(
    client: TestClient, make_user: Callable[..., Any]
) -> None:
    make_user()
    assert reset(client, ANSWERS, "short") == 422
    assert reset(client, ANSWERS, "correct horse") == 422


def test_a_locked_reset_is_429(
    client: TestClient,
    make_user: Callable[..., Any],
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    make_user()
    now = [time.monotonic()]
    monkeypatch.setattr(time, "monotonic", lambda: now[0])
    for _ in range(5):
        reset(client, ["x", "y", "z"], "a brand new horse")
    assert reset(client, ANSWERS, "a brand new horse") == 429


def test_a_reset_with_a_too_long_password_is_422(client: TestClient) -> None:
    assert reset(client, ANSWERS, "p" * 201) == 422
