"""Editing and deleting a pie, and replacing its allocations."""

from typing import TYPE_CHECKING, Any

import pytest

if TYPE_CHECKING:
    from fastapi.testclient import TestClient


Ids = tuple[int, int, int]


@pytest.fixture
def ids(client: TestClient, make_user) -> Ids:  # type: ignore[no-untyped-def]
    user = make_user()
    base = "/api/v1/users/me/accounts"
    account = client.post(base, json={"name": "ISA", "account_type": "ISA"}).json()
    pie = client.post(f"{base}/{account['id']}/pies", json={"name": "Tech"}).json()
    return int(user.id), int(account["id"]), int(pie["id"])


def pies_url(ids: Ids) -> str:
    return f"/api/v1/users/me/accounts/{ids[1]}/pies"


def pie_url(ids: Ids, suffix: str = "") -> str:
    return f"{pies_url(ids)}/{ids[2]}{suffix}"


def allocate(client: TestClient, ids: Ids, *pairs: tuple[str, float]) -> None:
    body = {"allocations": [{"symbol": s, "target_pct": p} for s, p in pairs]}
    assert client.put(pie_url(ids, "/holdings"), json=body).status_code == 200


def hold(client: TestClient, ids: Ids, ticker: str, quantity: float) -> None:
    response = client.post(
        f"/api/v1/users/me/accounts/{ids[1]}/holdings",
        json={"ticker": ticker, "quantity": quantity, "average_price": 10},
    )
    assert response.status_code == 201


def move(client: TestClient, ids: Ids, action: str, symbol: str, percent: float) -> Any:
    return client.post(pie_url(ids, f"/{action}"), json={"symbol": symbol, "percent": percent})


def test_a_pie_is_updated_partially(client: TestClient, ids: Ids) -> None:
    client.patch(pie_url(ids), json={"description": "Big tech", "icon": "bs:BsBank"})
    body = client.patch(pie_url(ids), json={"name": "Energy"}).json()
    assert (body["name"], body["description"], body["icon"]) == ("Energy", "Big tech", "bs:BsBank")


def test_updating_to_another_pies_name_is_409(client: TestClient, ids: Ids) -> None:
    client.post(pies_url(ids), json={"name": "Energy"})
    assert client.patch(pie_url(ids), json={"name": "ENERGY"}).status_code == 409


@pytest.mark.parametrize("body", [{"name": ""}, {"name": "n" * 101}, {"icon": "i" * 101}])
def test_invalid_details_are_422(client: TestClient, ids: Ids, body: dict[str, str]) -> None:
    assert client.patch(pie_url(ids), json=body).status_code == 422


def test_an_unknown_pie_is_404(client: TestClient, ids: Ids) -> None:
    missing = f"{pies_url(ids)}/9999"
    assert client.patch(missing, json={"name": "x"}).status_code == 404
    assert client.delete(missing).status_code == 404
    assert client.get(f"{missing}/holdings").status_code == 404
    assert client.put(f"{missing}/holdings", json={"allocations": []}).status_code == 404


def test_an_empty_pie_is_deleted(client: TestClient, ids: Ids) -> None:
    assert client.delete(pie_url(ids)).status_code == 204
    assert client.get(pies_url(ids)).json() == []


def test_a_pie_with_quantity_is_409_and_kept(client: TestClient, ids: Ids) -> None:
    hold(client, ids, "AAPL", 2)
    allocate(client, ids, ("AAPL", 100))
    move(client, ids, "import", "AAPL", 100)
    assert client.delete(pie_url(ids)).status_code == 409
    assert len(client.get(pies_url(ids)).json()) == 1


def test_a_new_pie_has_no_holdings(client: TestClient, ids: Ids) -> None:
    assert client.get(pie_url(ids, "/holdings")).json() == []


def test_allocations_are_replaced_as_one_set(client: TestClient, ids: Ids) -> None:
    allocate(client, ids, ("aapl", 60), ("MSFT", 40))
    allocate(client, ids, ("AAPL", 33.33), ("MSFT", 33.33), ("NVDA", 33.34))
    rows = client.get(pie_url(ids, "/holdings")).json()
    assert [(r["symbol"], r["target_pct"]) for r in rows] == [
        ("AAPL", 33.33),
        ("MSFT", 33.33),
        ("NVDA", 33.34),
    ]


@pytest.mark.parametrize(
    "allocations",
    [
        [{"symbol": "A", "target_pct": 60}],
        [{"symbol": "A", "target_pct": 50}, {"symbol": "a", "target_pct": 50}],
        [{"symbol": "A", "target_pct": 99.999}, {"symbol": "B", "target_pct": 0.001}],
        [{"symbol": "A", "target_pct": 0}, {"symbol": "B", "target_pct": 100}],
        [{"symbol": "A", "target_pct": 101}],
        [{"symbol": " ", "target_pct": 100}],
    ],
)
def test_an_invalid_set_is_422_and_stores_nothing(
    client: TestClient, ids: Ids, allocations: list[dict[str, object]]
) -> None:
    allocate(client, ids, ("KEEP", 100))
    response = client.put(pie_url(ids, "/holdings"), json={"allocations": allocations})
    assert response.status_code == 422
    assert [r["symbol"] for r in client.get(pie_url(ids, "/holdings")).json()] == ["KEEP"]
