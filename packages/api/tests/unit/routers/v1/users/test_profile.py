"""Updating and deleting a user."""

import base64
from typing import TYPE_CHECKING, Any

import pytest

if TYPE_CHECKING:
    from collections.abc import Callable

    from equicast import EquiCast
    from fastapi.testclient import TestClient


PNG = b"\x89PNG\r\n"
PNG_URL = "data:image/png;base64," + base64.b64encode(PNG).decode()


def url(user_id: int, tail: str = "") -> str:
    return f"/api/v1/users/me{tail}"


# --- profile ------------------------------------------------------------------------------------


def test_the_profile_can_be_updated(client: TestClient, make_user: Callable[..., Any]) -> None:
    user = make_user()
    response = client.put(
        url(user.id, "/profile"),
        json={
            "username": "alice2",
            "first_name": "Alice",
            "last_name": "Smith",
            "picture": PNG_URL,
        },
    )
    assert response.status_code == 200
    body = response.json()
    assert (body["username"], body["first_name"], body["last_name"]) == ("alice2", "Alice", "Smith")
    assert body["picture"] == PNG_URL


def test_the_picture_can_be_removed(client: TestClient, make_user: Callable[..., Any]) -> None:
    user = make_user()
    client.put(url(user.id, "/profile"), json={"username": "alice", "picture": PNG_URL})
    body = client.put(url(user.id, "/profile"), json={"username": "alice", "picture": None}).json()
    assert body["picture"] is None


def test_the_profile_is_stored(
    client: TestClient, make_user: Callable[..., Any], equicast: EquiCast
) -> None:
    user = make_user()
    client.put(url(user.id, "/profile"), json={"username": "alice", "picture": PNG_URL})
    assert [(p.username, p.picture, p.picture_type) for p in equicast.profiles()] == [
        ("alice", PNG, "image/png")
    ]


def test_an_signed_out_profile_is_401(client: TestClient) -> None:
    assert client.put(url(999, "/profile"), json={"username": "x"}).status_code == 401


def test_a_name_taken_by_another_user_is_409(
    client: TestClient, make_user: Callable[..., Any]
) -> None:
    make_user("alice")
    bob = make_user("bob")
    assert client.put(url(bob.id, "/profile"), json={"username": "ALICE"}).status_code == 409


@pytest.mark.parametrize(
    "body",
    [
        {"username": ""},
        {"username": "alice", "picture": "not a data url"},
        {"username": "alice", "picture": "data:image/png;base64,@@@@"},
        {"username": "alice", "picture": "data:image/gif;base64,AAAA"},
        {"username": "x" * 101},
        {"username": "alice", "first_name": "x" * 101},
        {},
    ],
)
def test_an_invalid_profile_is_422(
    client: TestClient, make_user: Callable[..., Any], body: dict[str, object]
) -> None:
    user = make_user()
    assert client.put(url(user.id, "/profile"), json=body).status_code == 422


# --- delete -------------------------------------------------------------------------------------


def test_an_account_is_deleted_with_its_password(
    client: TestClient, make_user: Callable[..., Any], equicast: EquiCast
) -> None:
    user = make_user()
    response = client.request("DELETE", url(user.id), json={"password": "correct horse"})
    assert response.status_code == 204
    assert equicast.profiles() == []


def test_a_wrong_password_keeps_the_account(
    client: TestClient, make_user: Callable[..., Any], equicast: EquiCast
) -> None:
    user = make_user()
    assert (
        client.request("DELETE", url(user.id), json={"password": "wrong horse"}).status_code == 401
    )
    assert equicast.profiles() != []


def test_deleting_an_signed_out_is_401(client: TestClient) -> None:
    assert client.request("DELETE", url(999), json={"password": "x"}).status_code == 401


def test_deleting_needs_a_password(client: TestClient, make_user: Callable[..., Any]) -> None:
    user = make_user()
    assert client.request("DELETE", url(user.id), json={}).status_code == 422
