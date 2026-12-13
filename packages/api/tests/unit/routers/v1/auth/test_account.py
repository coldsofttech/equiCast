"""Account status, registration and login."""

import logging
from typing import TYPE_CHECKING, Any

import pytest

if TYPE_CHECKING:
    from collections.abc import Callable

    from equicast import EquiCast
    from fastapi.testclient import TestClient


BASE = "/api/v1/auth"


RECOVERY = [
    {"question": 0, "answer": "Tom and Jerry"},
    {"question": 1, "answer": "Springfield"},
    {"question": 2, "answer": "Rex"},
]


ANSWERS = ["tom and jerry", "SPRINGFIELD", "rex"]


def test_status_with_no_accounts(client: TestClient) -> None:
    assert client.get(f"{BASE}/status").json() == {
        "registered": False,
        "usernames": [],
        "profiles": [],
    }


def test_status_lists_the_accounts_oldest_first(
    client: TestClient, make_user: Callable[..., Any]
) -> None:
    make_user("carol")
    make_user("alice")
    body = client.get(f"{BASE}/status").json()
    assert body["registered"] is True
    assert body["usernames"] == ["carol", "alice"]
    assert [p["username"] for p in body["profiles"]] == ["carol", "alice"]
    assert [p["picture"] for p in body["profiles"]] == [None, None]


def test_status_shows_a_picture_as_a_data_url(
    client: TestClient,
    make_user: Callable[..., Any],
    equicast: EquiCast,
) -> None:
    make_user()
    equicast.login("alice", "correct horse").profile.update(
        "alice", "", "", b"\x89PNG", "image/png"
    )
    [tile] = client.get(f"{BASE}/status").json()["profiles"]
    assert tile["picture"] == "data:image/png;base64,iVBORw=="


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


def test_register_with_security_answers(client: TestClient, equicast: EquiCast) -> None:
    body = {"username": "alice", "password": "correct horse", "recovery": RECOVERY}
    client.post(f"{BASE}/register", json=body)
    assert equicast.login("alice", "correct horse").profile.recovery_choices() == [0, 1, 2]


def test_register_without_answers_leaves_recovery_unset(
    client: TestClient, equicast: EquiCast
) -> None:
    client.post(f"{BASE}/register", json={"username": "alice", "password": "correct horse"})
    assert equicast.login("alice", "correct horse").profile.recovery_choices() == []


def test_a_taken_username_is_409(client: TestClient, make_user: Callable[..., Any]) -> None:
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


def test_login_returns_the_user(client: TestClient, make_user: Callable[..., Any]) -> None:
    user = make_user()
    response = client.post(f"{BASE}/login", json={"username": "alice", "password": "correct horse"})
    assert response.status_code == 200
    assert response.json()["user"]["id"] == user.id


def test_login_ignores_surrounding_spaces_in_the_name(
    client: TestClient, make_user: Callable[..., Any]
) -> None:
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
    make_user: Callable[..., Any],
    username: str,
    password: str,
) -> None:
    make_user()
    response = client.post(f"{BASE}/login", json={"username": username, "password": password})
    assert response.status_code == 401
    assert response.json()["detail"] == "invalid username or password"


def test_a_failed_login_is_logged_without_the_details(
    client: TestClient,
    make_user: Callable[..., Any],
    caplog: pytest.LogCaptureFixture,
) -> None:
    make_user()
    with caplog.at_level(logging.WARNING, logger="equicast.api"):
        client.post(f"{BASE}/login", json={"username": "alice", "password": "wrong horse"})
    assert "sign-in failed: wrong username or password" in caplog.text
    assert "wrong horse" not in caplog.text


def test_login_with_a_missing_field_is_422(client: TestClient) -> None:
    assert client.post(f"{BASE}/login", json={"username": "alice"}).status_code == 422
