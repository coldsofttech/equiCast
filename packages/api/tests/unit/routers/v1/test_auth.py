import logging
import time
from types import SimpleNamespace

import pytest
from fastapi.testclient import TestClient

BASE = "/api/v1/auth"
RECOVERY = [
    {"question": 0, "answer": "Tom and Jerry"},
    {"question": 1, "answer": "Springfield"},
    {"question": 2, "answer": "Rex"},
]
ANSWERS = ["tom and jerry", "SPRINGFIELD", "rex"]


# --- status -------------------------------------------------------------------------------------


def test_status_with_no_accounts(client: TestClient) -> None:
    assert client.get(f"{BASE}/status").json() == {
        "registered": False,
        "usernames": [],
        "profiles": [],
    }


def test_status_lists_the_accounts_oldest_first(client: TestClient, make_user) -> None:  # type: ignore[no-untyped-def]
    make_user("carol")
    make_user("alice")
    body = client.get(f"{BASE}/status").json()
    assert body["registered"] is True
    assert body["usernames"] == ["carol", "alice"]
    assert [p["username"] for p in body["profiles"]] == ["carol", "alice"]
    assert [p["picture"] for p in body["profiles"]] == [None, None]


def test_status_shows_a_picture_as_a_data_url(
    client: TestClient,
    make_user,
    stores: SimpleNamespace,  # type: ignore[no-untyped-def]
) -> None:
    user = make_user()
    stores.users.update_profile(user.id, "alice", "", "", b"\x89PNG", "image/png")
    [tile] = client.get(f"{BASE}/status").json()["profiles"]
    assert tile["picture"] == "data:image/png;base64,iVBORw=="


# --- register -----------------------------------------------------------------------------------


def test_register_creates_the_account(client: TestClient) -> None:
    response = client.post(
        f"{BASE}/register", json={"username": "alice", "password": "correct horse"}
    )
    assert response.status_code == 201
    body = response.json()
    assert body["username"] == "alice"
    assert body["currency"] == "GBP"
    assert isinstance(body["id"], int)
    assert "password" not in body
    assert "salt" not in body


def test_register_with_security_answers(client: TestClient, stores: SimpleNamespace) -> None:
    body = {"username": "alice", "password": "correct horse", "recovery": RECOVERY}
    user_id = client.post(f"{BASE}/register", json=body).json()["id"]
    assert stores.users.recovery_choices(user_id) == [0, 1, 2]


def test_register_without_answers_leaves_recovery_unset(
    client: TestClient, stores: SimpleNamespace
) -> None:
    user_id = client.post(
        f"{BASE}/register", json={"username": "alice", "password": "correct horse"}
    ).json()["id"]
    assert stores.users.recovery_choices(user_id) == []


def test_a_taken_username_is_409(client: TestClient, make_user) -> None:  # type: ignore[no-untyped-def]
    make_user("alice")
    response = client.post(
        f"{BASE}/register", json={"username": "ALICE", "password": "correct horse"}
    )
    assert response.status_code == 409
    assert "already taken" in response.json()["detail"]


@pytest.mark.parametrize(
    "body",
    [
        {"username": "", "password": "correct horse"},
        {"username": "   ", "password": "correct horse"},
        {"username": "alice", "password": "short"},
        {"username": "alice", "password": "correct horse", "recovery": RECOVERY[:2]},
        {"username": "alice", "password": "correct horse", "recovery": [*RECOVERY, RECOVERY[0]]},
        {
            "username": "alice",
            "password": "correct horse",
            "recovery": [{"question": 5, "answer": "x"}, *RECOVERY[1:]],
        },
        {
            "username": "alice",
            "password": "correct horse",
            "recovery": [{"question": 0, "answer": "  "}, *RECOVERY[1:]],
        },
        {"username": "x" * 101, "password": "correct horse"},
        {"username": "alice", "password": "p" * 201},
        {"password": "correct horse"},
        {},
    ],
)
def test_an_invalid_registration_is_422(client: TestClient, body: dict[str, object]) -> None:
    assert client.post(f"{BASE}/register", json=body).status_code == 422


def test_a_rejected_registration_creates_nothing(client: TestClient) -> None:
    client.post(f"{BASE}/register", json={"username": "alice", "password": "short"})
    assert client.get(f"{BASE}/status").json()["registered"] is False


# --- login --------------------------------------------------------------------------------------


def test_login_returns_the_user(client: TestClient, make_user) -> None:  # type: ignore[no-untyped-def]
    user = make_user()
    response = client.post(f"{BASE}/login", json={"username": "alice", "password": "correct horse"})
    assert response.status_code == 200
    assert response.json()["id"] == user.id


def test_login_ignores_surrounding_spaces_in_the_name(client: TestClient, make_user) -> None:  # type: ignore[no-untyped-def]
    make_user()
    response = client.post(
        f"{BASE}/login", json={"username": "  alice ", "password": "correct horse"}
    )
    assert response.status_code == 200


@pytest.mark.parametrize(
    ("username", "password"), [("alice", "wrong horse"), ("nobody", "correct horse")]
)
def test_a_wrong_login_is_401_with_the_same_message(
    client: TestClient,
    make_user,
    username: str,
    password: str,  # type: ignore[no-untyped-def]
) -> None:
    make_user()
    response = client.post(f"{BASE}/login", json={"username": username, "password": password})
    assert response.status_code == 401
    assert response.json()["detail"] == "invalid username or password"


def test_a_failed_login_is_logged_without_the_details(
    client: TestClient,
    make_user,
    caplog: pytest.LogCaptureFixture,  # type: ignore[no-untyped-def]
) -> None:
    make_user()
    with caplog.at_level(logging.WARNING, logger="equicast.api"):
        client.post(f"{BASE}/login", json={"username": "alice", "password": "wrong horse"})
    assert "sign-in failed: wrong username or password" in caplog.text
    assert "wrong horse" not in caplog.text


def test_login_with_a_missing_field_is_422(client: TestClient) -> None:
    assert client.post(f"{BASE}/login", json={"username": "alice"}).status_code == 422


# --- the security questions ---------------------------------------------------------------------


def test_the_questions_come_in_three_sets_of_five(client: TestClient) -> None:
    sets = client.get(f"{BASE}/recovery/questions").json()["sets"]
    assert [len(s) for s in sets] == [5, 5, 5]
    assert sets[0][0].startswith("What was the name of your favourite")


def test_an_account_prompt_lists_its_chosen_questions(client: TestClient, make_user) -> None:  # type: ignore[no-untyped-def]
    make_user()
    sets = client.get(f"{BASE}/recovery/questions").json()["sets"]
    prompt = client.get(f"{BASE}/recovery/alice").json()["questions"]
    assert prompt == [sets[0][0], sets[1][1], sets[2][2]]


def test_the_prompt_of_an_unknown_user_is_404(client: TestClient) -> None:
    assert client.get(f"{BASE}/recovery/nobody").status_code == 404


def test_the_prompt_of_an_account_without_questions_is_404(client: TestClient, make_user) -> None:  # type: ignore[no-untyped-def]
    make_user(recovery=False)
    response = client.get(f"{BASE}/recovery/alice")
    assert response.status_code == 404
    assert "no security questions" in response.json()["detail"]


def test_a_username_that_looks_like_a_route_is_still_a_user_lookup(client: TestClient) -> None:
    assert client.get(f"{BASE}/recovery/verify").status_code in (404, 405)


# --- verify -------------------------------------------------------------------------------------


def verify(client: TestClient, answers: list[str], username: str = "alice") -> int:
    return client.post(
        f"{BASE}/recovery/verify", json={"username": username, "answers": answers}
    ).status_code


def test_correct_answers_verify(client: TestClient, make_user) -> None:  # type: ignore[no-untyped-def]
    make_user()
    assert verify(client, ANSWERS) == 204


def test_wrong_answers_are_401_and_logged(
    client: TestClient,
    make_user,
    caplog: pytest.LogCaptureFixture,  # type: ignore[no-untyped-def]
) -> None:
    make_user()
    with caplog.at_level(logging.WARNING, logger="equicast.api"):
        assert verify(client, ["x", "y", "z"]) == 401
    assert "password recovery failed: wrong security answers" in caplog.text


def test_verify_for_an_unknown_user_or_without_questions_is_404(
    client: TestClient,
    make_user,  # type: ignore[no-untyped-def]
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
    make_user,
    caplog: pytest.LogCaptureFixture,
    monkeypatch: pytest.MonkeyPatch,  # type: ignore[no-untyped-def]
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


# --- reset --------------------------------------------------------------------------------------


def reset(client: TestClient, answers: list[str], new: str, username: str = "alice") -> int:
    return client.post(
        f"{BASE}/recovery/reset",
        json={"username": username, "answers": answers, "new_password": new},
    ).status_code


def test_a_reset_replaces_the_password(client: TestClient, make_user) -> None:  # type: ignore[no-untyped-def]
    make_user()
    assert reset(client, ANSWERS, "a brand new horse") == 204
    login = {"username": "alice", "password": "a brand new horse"}
    assert client.post(f"{BASE}/login", json=login).status_code == 200
    old = {"username": "alice", "password": "correct horse"}
    assert client.post(f"{BASE}/login", json=old).status_code == 401


def test_a_reset_with_wrong_answers_is_401(client: TestClient, make_user) -> None:  # type: ignore[no-untyped-def]
    make_user()
    assert reset(client, ["x", "y", "z"], "a brand new horse") == 401


def test_a_reset_for_an_unknown_user_is_404(client: TestClient) -> None:
    assert reset(client, ANSWERS, "a brand new horse", "nobody") == 404


def test_a_short_or_reused_new_password_is_422(client: TestClient, make_user) -> None:  # type: ignore[no-untyped-def]
    make_user()
    assert reset(client, ANSWERS, "short") == 422
    assert reset(client, ANSWERS, "correct horse") == 422


def test_a_locked_reset_is_429(
    client: TestClient,
    make_user,
    monkeypatch: pytest.MonkeyPatch,  # type: ignore[no-untyped-def]
) -> None:
    make_user()
    now = [time.monotonic()]
    monkeypatch.setattr(time, "monotonic", lambda: now[0])
    for _ in range(5):
        reset(client, ["x", "y", "z"], "a brand new horse")
    assert reset(client, ANSWERS, "a brand new horse") == 429


def test_a_reset_with_a_too_long_password_is_422(client: TestClient) -> None:
    assert reset(client, ANSWERS, "p" * 201) == 422
