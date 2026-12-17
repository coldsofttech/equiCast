"""GET /users/me/accounts/{id}/info: an account's own details, nothing valued."""

from typing import Any

import pytest
from fastapi.testclient import TestClient

NEW = {
    "name": "My ISA",
    "account_type": "ISA",
    "description": "Tax free",
    "vendor": "Vanguard",
    "icon": "bs:BsBank",
}


def url(tail: str = "") -> str:
    return f"/api/v1/users/me/accounts{tail}"


@pytest.fixture
def user_id(make_user) -> int:  # type: ignore[no-untyped-def]
    return int(make_user().id)


def test_the_info_is_the_accounts_own_details(client: TestClient, user_id: int) -> None:
    created = client.post(url(), json=NEW).json()
    body = client.get(url(f"/{created['id']}/info")).json()
    assert body == {"id": created["id"], **NEW, "has_transactions": False}


def test_the_info_carries_no_valuation(client: TestClient, user_id: int) -> None:
    created = client.post(url(), json=NEW).json()
    body = client.get(url(f"/{created['id']}/info")).json()
    assert set(body) == {
        "id",
        "name",
        "description",
        "account_type",
        "vendor",
        "icon",
        "has_transactions",
    }


def test_an_unknown_account_is_404(client: TestClient, user_id: int) -> None:
    assert client.get(url("/999/info")).status_code == 404


def test_another_users_account_is_404(client: TestClient, user_id: int, make_user) -> None:  # type: ignore[no-untyped-def]
    mine = client.post(url(), json=NEW).json()["id"]
    make_user("other")
    assert client.get(url(f"/{mine}/info")).status_code == 404


def test_signed_out_is_401(client: TestClient) -> None:
    assert client.get(url("/1/info")).status_code == 401


def test_info_says_whether_the_account_has_transactions(
    client: TestClient,
    user_id: int,
    equicast: Any,
) -> None:
    created = client.post(url(), json=NEW).json()
    assert client.get(url(f"/{created['id']}/info")).json()["has_transactions"] is False
    session = equicast.login("alice", "correct horse")
    session.transactions.add(created["id"], "AAPL", "2026-01-02", "BUY", 2, 10, None, 0)
    assert client.get(url(f"/{created['id']}/info")).json()["has_transactions"] is True
