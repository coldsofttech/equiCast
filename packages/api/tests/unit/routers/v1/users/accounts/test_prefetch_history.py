"""The account screens queue their holdings' history to be downloaded in the background."""

from typing import Any

import pytest
from fastapi.testclient import TestClient

BASE = "/api/v1/users/me/accounts"


@pytest.fixture
def account_id(client: TestClient, make_user) -> int:  # type: ignore[no-untyped-def]
    make_user()
    account = client.post(BASE, json={"name": "ISA", "account_type": "ISA"}).json()
    holding = {"ticker": "AAPL", "quantity": 2, "average_price": 100.0}
    client.post(f"{BASE}/{account['id']}/holdings", json=holding).raise_for_status()
    return int(account["id"])


def test_listing_accounts_queues_the_history_of_the_holdings(
    client: TestClient,
    account_id: int,
    prefetch: Any,
    market: Any,
) -> None:
    assert client.get(BASE).status_code == 200
    assert [symbols for _, symbols in prefetch.requests] == [["AAPL"]]
    assert market.called("history") == []


def test_opening_an_account_queues_the_history_of_its_holdings(
    client: TestClient,
    account_id: int,
    prefetch: Any,
) -> None:
    assert client.get(f"{BASE}/{account_id}").status_code == 200
    assert [symbols for _, symbols in prefetch.requests] == [["AAPL"]]
