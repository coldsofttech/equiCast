import pytest
from equicast import EquiCast
from fastapi.testclient import TestClient

URL = "/api/v1/users/me/accounts/page"


@pytest.fixture
def user_id(make_user) -> int:  # type: ignore[no-untyped-def]
    return int(make_user().id)


def _add(client: TestClient, *names: str) -> None:
    for name in names:
        client.post("/api/v1/users/me/accounts", json={"name": name, "account_type": "ISA"})


def test_a_user_without_accounts_gets_an_empty_page(client: TestClient, user_id: int) -> None:
    assert client.get(URL).json() == {"total": 0, "items": []}


def test_a_page_holds_its_accounts_and_the_total(client: TestClient, user_id: int) -> None:
    _add(client, "A", "B", "C")
    first = client.get(URL, params={"page": 1, "size": 2}).json()
    second = client.get(URL, params={"page": 2, "size": 2}).json()
    assert (first["total"], [a["name"] for a in first["items"]]) == (3, ["A", "B"])
    assert (second["total"], [a["name"] for a in second["items"]]) == (3, ["C"])


def test_a_page_past_the_end_is_empty(client: TestClient, user_id: int) -> None:
    _add(client, "A")
    assert client.get(URL, params={"page": 9}).json() == {"total": 1, "items": []}


@pytest.mark.parametrize("params", [{"page": 0}, {"size": 0}, {"size": 101}])
def test_bad_paging_is_422(client: TestClient, user_id: int, params: dict[str, int]) -> None:
    assert client.get(URL, params=params).status_code == 422


def test_a_signed_out_request_is_401(client: TestClient) -> None:
    assert client.get(URL).status_code == 401


def test_a_page_sorts_all_accounts_by_name(client: TestClient, user_id: int) -> None:
    _add(client, "b", "C", "a")
    asc = client.get(URL, params={"size": 2, "sort": "name"}).json()
    desc = client.get(URL, params={"size": 2, "sort": "name", "order": "desc"}).json()
    assert [a["name"] for a in asc["items"]] == ["a", "b"]
    assert [a["name"] for a in desc["items"]] == ["C", "b"]


@pytest.mark.parametrize("sort", ["value", "profit", "profit_pct", "pies", "holdings"])
def test_a_page_sorts_by_a_valued_column(client: TestClient, user_id: int, sort: str) -> None:
    _add(client, "A", "B")
    body = client.get(URL, params={"sort": sort, "order": "desc"}).json()
    assert body["total"] == 2
    assert len(body["items"]) == 2


def test_an_unknown_sort_is_422(client: TestClient, user_id: int) -> None:
    assert client.get(URL, params={"sort": "nope"}).status_code == 422


def test_valued_columns_order_all_accounts_not_just_the_page(
    client: TestClient, user_id: int, equicast: EquiCast
) -> None:
    _add(client, "A", "B", "C")
    session = equicast.login("alice", "correct horse")
    ids = {a.name: a.id for a in session.accounts.list()}
    session.pies.add(ids["C"], "Core")
    session.pies.add(ids["C"], "More")
    session.pies.add(ids["B"], "Core")
    desc = client.get(URL, params={"size": 2, "sort": "pies", "order": "desc"}).json()
    asc = client.get(URL, params={"size": 2, "sort": "pies", "order": "asc"}).json()
    assert [a["name"] for a in desc["items"]] == ["C", "B"]
    assert [a["name"] for a in asc["items"]] == ["A", "B"]
