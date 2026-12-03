import pytest
from equicast import Pie
from fastapi.testclient import TestClient

from equicast_api.routers.v1.users.accounts import pies as module


@pytest.fixture
def ids(client: TestClient, make_user) -> tuple[int, int]:  # type: ignore[no-untyped-def]
    user = make_user()
    account = client.post(
        f"/api/v1/users/{user.id}/accounts", json={"name": "ISA", "account_type": "ISA"}
    ).json()
    return int(user.id), int(account["id"])


def url(ids: tuple[int, int]) -> str:
    return f"/api/v1/users/{ids[0]}/accounts/{ids[1]}/pies"


def test_the_response_copies_a_pie() -> None:
    assert module._response(Pie(3, 1, "Tech", "Big tech", "rocket")).model_dump() == {
        "id": 3,
        "name": "Tech",
        "description": "Big tech",
        "icon": "rocket",
    }


def test_the_dependency_builds_one_store_per_process() -> None:
    module.get_pie_store.cache_clear()
    assert module.get_pie_store() is module.get_pie_store()


def test_an_account_starts_without_pies(client: TestClient, ids: tuple[int, int]) -> None:
    assert client.get(url(ids)).json() == []


def test_a_pie_is_added(client: TestClient, ids: tuple[int, int]) -> None:
    response = client.post(
        url(ids), json={"name": "Tech", "description": "Big tech", "icon": "bs:BsBank"}
    )
    assert response.status_code == 201
    body = response.json()
    assert (body["name"], body["description"], body["icon"]) == ("Tech", "Big tech", "bs:BsBank")


def test_only_a_name_is_needed(client: TestClient, ids: tuple[int, int]) -> None:
    body = client.post(url(ids), json={"name": "Core"}).json()
    assert (body["description"], body["icon"]) == ("", None)


def test_pies_are_listed_oldest_first(client: TestClient, ids: tuple[int, int]) -> None:
    for name in ("Zeta", "Alpha"):
        client.post(url(ids), json={"name": name})
    assert [p["name"] for p in client.get(url(ids)).json()] == ["Zeta", "Alpha"]


def test_a_duplicate_name_is_409_whatever_its_case(
    client: TestClient, ids: tuple[int, int]
) -> None:
    client.post(url(ids), json={"name": "Tech"})
    assert client.post(url(ids), json={"name": "TECH"}).status_code == 409


@pytest.mark.parametrize(
    "body",
    [
        {"name": ""},
        {"name": "  "},
        {"name": "n" * 101},
        {"name": "x", "description": "d" * 501},
        {"name": "x", "icon": "i" * 101},
        {},
    ],
)
def test_invalid_details_are_422(
    client: TestClient, ids: tuple[int, int], body: dict[str, object]
) -> None:
    assert client.post(url(ids), json=body).status_code == 422
    assert client.get(url(ids)).json() == []


def test_an_unknown_account_is_404(client: TestClient, ids: tuple[int, int]) -> None:
    other = f"/api/v1/users/{ids[0]}/accounts/999/pies"
    assert client.get(other).status_code == 404
    assert client.post(other, json={"name": "A"}).status_code == 404


def test_another_users_account_is_404(client: TestClient, ids: tuple[int, int], make_user) -> None:  # type: ignore[no-untyped-def]
    bob = make_user("bob")
    theirs = f"/api/v1/users/{bob.id}/accounts/{ids[1]}/pies"
    assert client.get(theirs).status_code == 404
    assert client.post(theirs, json={"name": "A"}).status_code == 404
