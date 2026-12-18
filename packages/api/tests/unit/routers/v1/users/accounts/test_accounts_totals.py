import pytest
from fastapi.testclient import TestClient

URL = "/api/v1/users/me/accounts/totals"


@pytest.fixture
def user_id(make_user) -> int:  # type: ignore[no-untyped-def]
    return int(make_user().id)


def test_a_user_without_accounts_has_zero_totals(client: TestClient, user_id: int) -> None:
    assert client.get(URL).json() == {
        "value": 0,
        "cost": 0,
        "profit": 0,
        "profit_pct": 0,
        "unpriced_count": 0,
    }


def test_the_totals_cover_every_account(client: TestClient, user_id: int) -> None:
    for name in ("A", "B", "C"):
        client.post("/api/v1/users/me/accounts", json={"name": name, "account_type": "ISA"})
    listed = client.get("/api/v1/users/me/accounts").json()
    totals = client.get(URL).json()
    assert totals["value"] == sum(a["value"] for a in listed)
    assert totals["cost"] == sum(a["cost"] for a in listed)


def test_a_signed_out_request_is_401(client: TestClient) -> None:
    assert client.get(URL).status_code == 401
