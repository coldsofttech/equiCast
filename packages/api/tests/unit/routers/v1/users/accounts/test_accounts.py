from types import SimpleNamespace

import pytest
from equicast import Account
from fastapi.testclient import TestClient

from equicast_api.routers.v1.users.accounts import accounts as module

NEW = {
    "name": "My ISA",
    "account_type": "ISA",
    "description": "Tax free",
    "vendor": "Vanguard",
    "icon": "bs:BsBank",
}


def url(user_id: int, tail: str = "") -> str:
    return f"/api/v1/users/{user_id}/accounts{tail}"


@pytest.fixture
def user_id(make_user) -> int:  # type: ignore[no-untyped-def]
    return int(make_user().id)


def test_the_response_copies_an_account() -> None:
    account = Account(3, 1, "My ISA", "ISA", "d", "v", "bank")
    assert module._response(account).model_dump() == {
        "id": 3,
        "name": "My ISA",
        "description": "d",
        "account_type": "ISA",
        "vendor": "v",
        "icon": "bank",
    }


def test_the_dependency_builds_one_store_per_process() -> None:
    module.get_account_store.cache_clear()
    assert module.get_account_store() is module.get_account_store()


def test_a_user_starts_without_accounts(client: TestClient, user_id: int) -> None:
    assert client.get(url(user_id)).json() == []


def test_an_account_is_created(client: TestClient, user_id: int) -> None:
    response = client.post(url(user_id), json=NEW)
    assert response.status_code == 201
    body = response.json()
    assert {k: body[k] for k in NEW} == NEW
    assert isinstance(body["id"], int)


def test_only_a_name_and_a_type_are_needed(client: TestClient, user_id: int) -> None:
    body = client.post(url(user_id), json={"name": "Plain", "account_type": "GIA"}).json()
    assert (body["description"], body["vendor"], body["icon"]) == ("", "", None)


def test_created_accounts_are_listed_oldest_first(client: TestClient, user_id: int) -> None:
    for name in ("Zeta", "Alpha"):
        client.post(url(user_id), json={"name": name, "account_type": "ISA"})
    assert [a["name"] for a in client.get(url(user_id)).json()] == ["Zeta", "Alpha"]


def test_one_account_can_be_fetched(client: TestClient, user_id: int) -> None:
    created = client.post(url(user_id), json=NEW).json()
    assert client.get(url(user_id, f"/{created['id']}")).json() == created


def test_creating_for_an_unknown_user_is_404(client: TestClient) -> None:
    assert client.post(url(999), json=NEW).status_code == 404


def test_a_duplicate_name_is_409(client: TestClient, user_id: int) -> None:
    client.post(url(user_id), json=NEW)
    response = client.post(url(user_id), json={**NEW, "name": "my isa"})
    assert response.status_code == 409


@pytest.mark.parametrize(
    "body",
    [
        {"name": "", "account_type": "ISA"},
        {"name": "X", "account_type": "STOCKS"},
        {"name": "X", "account_type": "isa"},
        {"name": "n" * 101, "account_type": "ISA"},
        {"name": "X", "account_type": "ISA", "description": "d" * 501},
        {"name": "X", "account_type": "ISA", "vendor": "v" * 101},
        {"name": "X", "account_type": "ISA", "icon": "i" * 101},
        {"name": "X"},
        {"account_type": "ISA"},
    ],
)
def test_invalid_details_are_422(client: TestClient, user_id: int, body: dict[str, object]) -> None:
    assert client.post(url(user_id), json=body).status_code == 422
    assert client.get(url(user_id)).json() == []


def test_an_unknown_account_is_404(client: TestClient, user_id: int) -> None:
    assert client.get(url(user_id, "/999")).status_code == 404
    assert client.put(url(user_id, "/999"), json=NEW).status_code == 404
    assert client.delete(url(user_id, "/999")).status_code == 404


def test_another_users_account_is_404(client: TestClient, user_id: int, make_user) -> None:  # type: ignore[no-untyped-def]
    other = make_user("bob")
    mine = client.post(url(user_id), json=NEW).json()["id"]
    assert client.get(url(other.id, f"/{mine}")).status_code == 404
    assert client.put(url(other.id, f"/{mine}"), json=NEW).status_code == 404
    assert client.delete(url(other.id, f"/{mine}")).status_code == 404
    assert client.get(url(user_id, f"/{mine}")).status_code == 200


def test_an_account_can_be_replaced(client: TestClient, user_id: int) -> None:
    created = client.post(url(user_id), json=NEW).json()
    changed = {"name": "Renamed", "account_type": "GIA"}
    body = client.put(url(user_id, f"/{created['id']}"), json=changed).json()
    assert (body["id"], body["name"], body["account_type"]) == (created["id"], "Renamed", "GIA")
    assert (body["description"], body["vendor"], body["icon"]) == ("", "", None)


def test_replacing_with_a_taken_name_is_409(client: TestClient, user_id: int) -> None:
    client.post(url(user_id), json={**NEW, "name": "One"})
    two = client.post(url(user_id), json={**NEW, "name": "Two"}).json()
    assert client.put(url(user_id, f"/{two['id']}"), json={**NEW, "name": "ONE"}).status_code == 409


def test_replacing_with_invalid_details_is_422(client: TestClient, user_id: int) -> None:
    created = client.post(url(user_id), json=NEW).json()
    response = client.put(
        url(user_id, f"/{created['id']}"), json={"name": "", "account_type": "ISA"}
    )
    assert response.status_code == 422


def test_an_account_is_deleted(client: TestClient, user_id: int) -> None:
    created = client.post(url(user_id), json=NEW).json()
    assert client.delete(url(user_id, f"/{created['id']}")).status_code == 204
    assert client.get(url(user_id)).json() == []


def test_deleting_an_account_removes_its_holdings_and_pies(
    client: TestClient, user_id: int, stores: SimpleNamespace
) -> None:
    created = client.post(url(user_id), json=NEW).json()
    stores.holdings.add(user_id, created["id"], "AAPL")
    stores.pies.add(user_id, created["id"], "Core")
    client.delete(url(user_id, f"/{created['id']}"))
    assert stores.holdings._holdings.for_account(created["id"]) == []
    assert stores.pies._pies.for_account(created["id"]) == []
