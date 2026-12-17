from __future__ import annotations

from typing import TYPE_CHECKING

import pytest

if TYPE_CHECKING:
    from fastapi.testclient import TestClient

ACCOUNTS = "/api/v1/users/me/accounts"


@pytest.fixture
def stored(monkeypatch: pytest.MonkeyPatch) -> dict[str, str]:
    websites: dict[str, str] = {}
    monkeypatch.setattr(
        "equicast_api._stored_icons.stored_icon_websites",
        lambda symbols: {s: websites[s] for s in symbols if s in websites},
    )
    return websites


def _account(client: TestClient) -> int:
    return int(client.post(ACCOUNTS, json={"name": "ISA", "account_type": "ISA"}).json()["id"])


def _hold(client: TestClient, account: int, ticker: str) -> None:
    body = {"ticker": ticker, "quantity": 1, "average_price": 10.0}
    client.post(f"{ACCOUNTS}/{account}/holdings", json=body).raise_for_status()


def test_an_account_without_holdings_has_no_icons(  # type: ignore[no-untyped-def]
    client: TestClient, make_user, stored: dict[str, str]
) -> None:
    make_user()
    response = client.get(f"{ACCOUNTS}/{_account(client)}/holding-icons")
    assert response.status_code == 200
    assert response.json() == {"icons": {}}


def test_a_holding_with_a_stored_icon_gets_its_link_and_the_others_null(  # type: ignore[no-untyped-def]
    client: TestClient, make_user, stored: dict[str, str]
) -> None:
    make_user()
    account = _account(client)
    _hold(client, account, "aapl")
    _hold(client, account, "xyz")
    stored["AAPL"] = "https://www.apple.com"
    response = client.get(f"{ACCOUNTS}/{account}/holding-icons")
    assert response.status_code == 200
    assert response.json() == {
        "icons": {
            "AAPL": "/api/v1/market/icon?website=https%3A%2F%2Fwww.apple.com",
            "XYZ": None,
        }
    }


def test_a_missing_account_is_404(client: TestClient, make_user) -> None:  # type: ignore[no-untyped-def]
    make_user()
    assert client.get(f"{ACCOUNTS}/9999/holding-icons").status_code == 404
