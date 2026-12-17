"""Adding a holding or committing an import puts its symbols first in the market sync's line."""

from __future__ import annotations

from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from fastapi.testclient import TestClient

ACCOUNTS = "/api/v1/users/me/accounts"
CSV = "ticker,no_of_shares,average_price\nAAPL,2,100\nMSFT,1,50\n"


def _account(client: TestClient) -> int:
    return int(client.post(ACCOUNTS, json={"name": "ISA", "account_type": "ISA"}).json()["id"])


def test_adding_a_holding_requests_its_symbol(  # type: ignore[no-untyped-def]
    client: TestClient, make_user, market_requests: list[list[str]]
) -> None:
    make_user()
    account = _account(client)
    holding = {"ticker": "AAPL", "quantity": 2, "average_price": 100.0}
    client.post(f"{ACCOUNTS}/{account}/holdings", json=holding).raise_for_status()
    assert market_requests == [["AAPL"]]


def test_committing_an_import_requests_every_symbol(  # type: ignore[no-untyped-def]
    client: TestClient, make_user, market_requests: list[list[str]]
) -> None:
    make_user()
    account = _account(client)
    preview = client.post(
        f"{ACCOUNTS}/{account}/imports", json={"source": "average_price", "content": CSV}
    )
    import_id = preview.json()["import_id"]
    client.post(f"/api/v1/users/me/imports/{import_id}/commit", json={}).raise_for_status()
    assert sorted(market_requests[-1]) == ["AAPL", "MSFT"]
