"""Importing trades into accounts by cost basis, and a file imported in parts."""

from typing import TYPE_CHECKING, Any

import pytest

if TYPE_CHECKING:
    from fastapi.testclient import TestClient


CSV = "ticker,no_of_shares,average_price\nAAPL,2,100\nMSFT,1,50\nbad,x,1\n"


@pytest.fixture
def ids(client: TestClient, make_user) -> tuple[int, int]:  # type: ignore[no-untyped-def]
    user = make_user()
    account = client.post(
        "/api/v1/users/me/accounts", json={"name": "ISA", "account_type": "ISA"}
    ).json()
    return int(user.id), int(account["id"])


def preview_url(ids: tuple[int, int]) -> str:
    return f"/api/v1/users/me/accounts/{ids[1]}/imports"


def preview(client: TestClient, ids: tuple[int, int], content: str = CSV):  # type: ignore[no-untyped-def]
    return client.post(preview_url(ids), json={"source": "average_price", "content": content})


TRADES = (
    "date,ticker,type,no_of_shares,price_native,external_id\n"
    "2024-01-01,AAPL,BUY,10,100,a\n"
    "2024-02-01,AAPL,SELL,4,150,b\n"
    "2024-03-01,MSFT,SELL,1,50,c\n"
)


def set_transaction_type(equicast: Any, value: str) -> None:
    from equicast._db._database import Database
    from sqlalchemy import text

    with Database.of(equicast.path).engine.begin() as connection:
        connection.execute(text("UPDATE users SET transaction_type = :value"), {"value": value})


def test_a_trades_file_in_an_average_cost_account_carries_a_note(
    client: TestClient, ids: tuple[int, int]
) -> None:
    body = client.post(preview_url(ids), json={"source": "trades", "content": TRADES}).json()

    assert [n.startswith("Your transaction type is average cost") for n in body["notes"]] == [True]
    assert preview(client, ids).json()["notes"] == []


def test_a_positions_file_is_unprocessable_in_a_per_transaction_account(
    client: TestClient, ids: tuple[int, int], equicast: Any
) -> None:
    set_transaction_type(equicast, "per_transaction")

    response = preview(client, ids)

    assert response.status_code == 422
    assert "per transaction" in response.json()["detail"]


def test_a_trades_file_in_a_per_transaction_account_has_no_note(
    client: TestClient, ids: tuple[int, int], equicast: Any
) -> None:
    set_transaction_type(equicast, "per_transaction")

    body = client.post(preview_url(ids), json={"source": "trades", "content": TRADES}).json()

    assert body["notes"] == []
