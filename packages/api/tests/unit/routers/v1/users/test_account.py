"""A user's password and security questions."""

from typing import TYPE_CHECKING, Any

import pytest

if TYPE_CHECKING:
    from collections.abc import Callable

    from equicast import EquiCast
    from fastapi.testclient import TestClient


def url(user_id: int, tail: str = "") -> str:
    return f"/api/v1/users/me{tail}"


# --- password -----------------------------------------------------------------------------------


def test_the_password_can_be_changed(
    client: TestClient, make_user: Callable[..., Any], equicast: EquiCast
) -> None:
    user = make_user()
    response = client.put(
        url(user.id, "/password"),
        json={"current_password": "correct horse", "new_password": "another horse"},
    )
    assert response.status_code == 204
    assert response.content == b""
    assert equicast.login("alice", "another horse").user.id == user.id


def test_a_wrong_current_password_is_401(client: TestClient, make_user: Callable[..., Any]) -> None:
    user = make_user()
    body = {"current_password": "wrong horse", "new_password": "another horse"}
    assert client.put(url(user.id, "/password"), json=body).status_code == 401


def test_an_signed_out_password_is_401(client: TestClient) -> None:
    body = {"current_password": "a" * 8, "new_password": "b" * 8}
    assert client.put(url(999, "/password"), json=body).status_code == 401


def test_a_short_or_reused_new_password_is_422(
    client: TestClient, make_user: Callable[..., Any]
) -> None:
    user = make_user()
    short = {"current_password": "correct horse", "new_password": "short"}
    same = {"current_password": "correct horse", "new_password": "correct horse"}
    assert client.put(url(user.id, "/password"), json=short).status_code == 422
    assert client.put(url(user.id, "/password"), json=same).status_code == 422


def test_too_long_passwords_are_422(client: TestClient, make_user: Callable[..., Any]) -> None:
    user = make_user()
    body = {"current_password": "correct horse", "new_password": "p" * 201}
    assert client.put(url(user.id, "/password"), json=body).status_code == 422


# --- security questions -------------------------------------------------------------------------


def test_the_chosen_questions_can_be_read(
    client: TestClient, make_user: Callable[..., Any]
) -> None:
    user = make_user()
    assert client.get(url(user.id, "/recovery")).json() == {"questions": [0, 1, 2]}


def test_no_questions_are_an_empty_list(client: TestClient, make_user: Callable[..., Any]) -> None:
    user = make_user(recovery=False)
    assert client.get(url(user.id, "/recovery")).json() == {"questions": []}


def test_the_questions_of_an_signed_out_are_401(client: TestClient) -> None:
    assert client.get(url(999, "/recovery")).status_code == 401


def test_the_questions_can_be_set_and_replaced(
    client: TestClient, make_user: Callable[..., Any]
) -> None:
    user = make_user(recovery=False)
    body = {
        "recovery": [
            {"question": 3, "answer": "a book"},
            {"question": 4, "answer": "acme"},
            {"question": 0, "answer": "fido"},
        ]
    }
    assert client.put(url(user.id, "/recovery"), json=body).status_code == 204
    assert client.get(url(user.id, "/recovery")).json() == {"questions": [3, 4, 0]}


def test_questions_for_an_signed_out_are_401(client: TestClient) -> None:
    body = {"recovery": [{"question": 0, "answer": "a"}] * 3}
    assert client.put(url(999, "/recovery"), json=body).status_code == 401


@pytest.mark.parametrize(
    "recovery",
    [
        [],
        [{"question": 0, "answer": "a"}] * 2,
        [{"question": 0, "answer": "a"}] * 4,
        [{"question": 7, "answer": "a"}] * 3,
        [{"question": 0, "answer": " "}] * 3,
        [{"question": 0, "answer": "a" * 101}] * 3,
    ],
)
def test_invalid_questions_are_422(
    client: TestClient, make_user: Callable[..., Any], recovery: list[dict[str, object]]
) -> None:
    user = make_user()
    assert client.put(url(user.id, "/recovery"), json={"recovery": recovery}).status_code == 422
    assert client.get(url(user.id, "/recovery")).json() == {"questions": [0, 1, 2]}
