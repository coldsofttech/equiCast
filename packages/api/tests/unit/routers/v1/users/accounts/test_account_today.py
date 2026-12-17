from fastapi.testclient import TestClient

BASE = "/api/v1/users/me/accounts"


def test_an_account_without_holdings_has_no_change(client: TestClient, make_user) -> None:  # type: ignore[no-untyped-def]
    make_user()
    account = client.post(BASE, json={"name": "ISA", "account_type": "ISA"}).json()
    response = client.get(f"{BASE}/{account['id']}/today")
    assert response.status_code == 200
    assert response.json() == {"change": None, "pct": None}


def test_a_missing_account_is_404(client: TestClient, make_user) -> None:  # type: ignore[no-untyped-def]
    make_user()
    assert client.get(f"{BASE}/9999/today").status_code == 404
