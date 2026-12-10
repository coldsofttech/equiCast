import pytest
from equicast import EquiCast
from fastapi.testclient import TestClient

Ids = tuple[int, int, int]


@pytest.fixture
def ids(client: TestClient, make_user, equicast: EquiCast) -> Ids:  # type: ignore[no-untyped-def]
    user = make_user()
    base = "/api/v1/users/me/accounts"
    account = client.post(base, json={"name": "ISA", "account_type": "ISA"}).json()
    pie = client.post(f"{base}/{account['id']}/pies", json={"name": "Tech"}).json()
    session = equicast.login("alice", "correct horse")
    found = (int(user.id), int(account["id"]), int(pie["id"]))
    session.transactions.add(found[1], "AAPL", "2026-01-02", "BUY", 2, 10, None, found[2])
    session.transactions.add(found[1], "MSFT", "2026-01-03", "BUY", 1, 20)
    return found


def test_an_account_lists_its_direct_and_pie_trades(client: TestClient, ids: Ids) -> None:
    body = client.get(f"/api/v1/users/me/accounts/{ids[1]}/transactions").json()
    assert body["total"] == 2
    assert {item["ticker"] for item in body["items"]} == {"AAPL", "MSFT"}


def test_a_pie_lists_only_its_own_trades(client: TestClient, ids: Ids) -> None:
    url = f"/api/v1/users/me/accounts/{ids[1]}/pies/{ids[2]}/transactions"
    body = client.get(url).json()
    assert [item["ticker"] for item in body["items"]] == ["AAPL"]


def test_a_missing_pie_is_404(client: TestClient, ids: Ids) -> None:
    url = f"/api/v1/users/me/accounts/{ids[1]}/pies/{ids[2] + 99}/transactions"
    assert client.get(url).status_code == 404
