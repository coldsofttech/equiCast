"""Tests for listing the quantities held without pricing them."""

from fastapi.testclient import TestClient


def _account_url(client: TestClient) -> str:
    account = client.post(
        "/api/v1/users/me/accounts", json={"name": "ISA", "account_type": "ISA"}
    ).json()
    return f"/api/v1/users/me/accounts/{account['id']}/holdings"


def test_lists_each_ticker_with_its_quantity(client: TestClient, make_user) -> None:  # type: ignore[no-untyped-def]
    make_user()
    url = _account_url(client)
    body = {"ticker": "AAPL", "quantity": 2.5, "average_price": 10}
    assert client.post(url, json=body).status_code == 201
    response = client.get(f"{url}/quantities")
    assert response.status_code == 200
    assert response.json() == [{"ticker": "AAPL", "quantity": 2.5}]


def test_an_account_without_holdings_lists_nothing(client: TestClient, make_user) -> None:  # type: ignore[no-untyped-def]
    make_user()
    assert client.get(f"{_account_url(client)}/quantities").json() == []


def test_an_unknown_account_is_not_found(client: TestClient, make_user) -> None:  # type: ignore[no-untyped-def]
    make_user()
    response = client.get("/api/v1/users/me/accounts/9999/holdings/quantities")
    assert response.status_code == 404
