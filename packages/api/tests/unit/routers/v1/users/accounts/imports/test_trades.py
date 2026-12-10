"""Importing trades, and how the account's cost basis changes it."""

from typing import TYPE_CHECKING

import pytest

if TYPE_CHECKING:
    from fastapi.testclient import TestClient


@pytest.fixture
def ids(client: TestClient, make_user) -> tuple[int, int]:  # type: ignore[no-untyped-def]
    user = make_user()
    account = client.post(
        "/api/v1/users/me/accounts", json={"name": "ISA", "account_type": "ISA"}
    ).json()
    return int(user.id), int(account["id"])


def preview_url(ids: tuple[int, int]) -> str:
    return f"/api/v1/users/me/accounts/{ids[1]}/imports"


def commit_url(ids: tuple[int, int], import_id: str) -> str:
    return f"/api/v1/users/me/imports/{import_id}/commit"


def holdings(client: TestClient, ids: tuple[int, int]) -> dict[str, tuple[float, float]]:
    rows = client.get(f"/api/v1/users/me/accounts/{ids[1]}/holdings").json()
    return {row["ticker"]: (row["quantity"], row["average_price"]) for row in rows}


TRADES = (
    "date,ticker,type,no_of_shares,price_native,external_id\n"
    "2024-01-01,AAPL,BUY,10,100,a\n"
    "2024-02-01,AAPL,SELL,4,150,b\n"
    "2024-03-01,MSFT,SELL,1,50,c\n"
)


OVERLAP = (
    "date,ticker,type,no_of_shares,price_native,external_id\n"
    "2024-02-01,AAPL,SELL,4,150,b\n"
    "2024-04-01,AAPL,BUY,4,200,d\n"
)


def test_a_trades_file_is_detected_and_replayed(client: TestClient, ids: tuple[int, int]) -> None:
    response = client.post(preview_url(ids), json={"source": "auto", "content": TRADES})

    body = response.json()
    assert (body["source"], body["kind"]) == ("trades", "trades")
    assert [t["trade_date"] for t in body["trades"]] == ["2024-01-01", "2024-02-01"]
    assert [(r["row_number"], r["ticker"]) for r in body["invalid_rows"]] == [(4, "MSFT")]
    assert holdings(client, ids) == {}

    committed = client.post(commit_url(ids, body["import_id"]), json={}).json()
    assert committed["trades_added"] == 2
    assert holdings(client, ids) == {"AAPL": (6, 100)}


def test_overlapping_trade_files_skip_what_is_already_there(
    client: TestClient, ids: tuple[int, int]
) -> None:
    first = client.post(preview_url(ids), json={"source": "trades", "content": TRADES}).json()
    client.post(commit_url(ids, first["import_id"]), json={})

    second = client.post(preview_url(ids), json={"source": "trades", "content": OVERLAP}).json()
    assert len(second["duplicates"]) == 1
    committed = client.post(commit_url(ids, second["import_id"]), json={}).json()

    assert (committed["trades_added"], committed["duplicates_skipped"]) == (1, 1)
    assert holdings(client, ids)["AAPL"][0] == 10
