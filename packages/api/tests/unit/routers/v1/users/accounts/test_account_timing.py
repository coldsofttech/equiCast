"""The Server-Timing header on the account endpoints, and one price lookup for the whole list."""

from types import SimpleNamespace

import pytest
from fastapi.testclient import TestClient

BASE = "/api/v1/users/me/accounts"
HOLDING = {"ticker": "AAPL", "quantity": 2, "average_price": 100.0}


@pytest.fixture
def two_accounts(client: TestClient, make_user) -> list[int]:  # type: ignore[no-untyped-def]
    make_user()
    ids = []
    for name in ("First", "Second"):
        account = client.post(BASE, json={"name": name, "account_type": "ISA"}).json()
        client.post(f"{BASE}/{account['id']}/holdings", json=HOLDING).raise_for_status()
        ids.append(int(account["id"]))
    return ids


def _phases(header: str) -> list[str]:
    return [part.split(";")[0].strip() for part in header.split(",")]


def test_the_list_reports_where_its_time_went(client: TestClient, two_accounts: list[int]) -> None:
    response = client.get(BASE)
    assert response.status_code == 200
    assert _phases(response.headers["Server-Timing"]) == ["db", "warm", "build"]


def test_the_detail_reports_where_its_time_went(
    client: TestClient, two_accounts: list[int]
) -> None:
    response = client.get(f"{BASE}/{two_accounts[0]}")
    assert response.status_code == 200
    assert _phases(response.headers["Server-Timing"]) == ["db", "warm", "build"]


def test_the_list_prices_every_account_in_one_lookup(
    client: TestClient, two_accounts: list[int], market: SimpleNamespace
) -> None:
    market.results["quote"] = SimpleNamespace(price=150.0, currency="")
    before = len(market.called("snapshots"))
    body = client.get(BASE).json()
    assert [account["value"] for account in body] == [300.0, 300.0]
    assert len(market.called("snapshots")) - before == 1
