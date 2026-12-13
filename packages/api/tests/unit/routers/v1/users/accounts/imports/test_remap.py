"""Previewing an import again with other symbols, and a file imported in parts."""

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


def commit_url(ids: tuple[int, int], import_id: str) -> str:
    return f"/api/v1/users/me/imports/{import_id}/commit"


def holdings(client: TestClient, ids: tuple[int, int]) -> dict[str, tuple[float, float]]:
    rows = client.get(f"/api/v1/users/me/accounts/{ids[1]}/holdings").json()
    return {row["ticker"]: (row["quantity"], row["average_price"]) for row in rows}


def preview(client: TestClient, ids: tuple[int, int], content: str = CSV):  # type: ignore[no-untyped-def]
    return client.post(preview_url(ids), json={"source": "average_price", "content": content})


T212 = (
    "Action,Time,ISIN,Ticker,Name,ID,No. of shares,Price / share,Currency (Price / share),"
    "Exchange rate\n"
    "Deposit,2024-01-01 09:00:00,,,,D1,,,,\n"
    "Market buy,2024-01-05 10:00:00,IE00B3XXRP09,VUSA,Vanguard,E1,3,68.2,GBX,1.0\n"
    "Market buy,2024-01-06 10:00:00,US0378331005,AAPL,Apple,E2,2,130,USD,1.25\n"
    "Stock split open,2024-02-01 08:00:00,US0378331005,AAPL,Apple,S1,,,,\n"
)


def t212(client: TestClient, ids: tuple[int, int], content: str = T212) -> Any:
    return client.post(preview_url(ids), json={"source": "auto", "content": content})


def remap_url(ids: tuple[int, int], import_id: str) -> str:
    return f"/api/v1/users/me/imports/{import_id}/remap"


def test_remap_previews_again_with_the_chosen_symbols_and_saves_nothing(
    client: TestClient, ids: tuple[int, int]
) -> None:
    body = t212(client, ids, T212.replace("GBX", "CHF")).json()
    assert [i["symbol"] for i in body["instruments"]] == [None, "AAPL"]

    response = client.post(
        remap_url(ids, body["import_id"]), json={"mappings": {"VUSA": "vusa.sw"}}
    )

    assert response.status_code == 200
    again = response.json()
    assert again["import_id"] == body["import_id"]
    assert [i["symbol"] for i in again["instruments"]] == ["VUSA.SW", "AAPL"]
    assert [t["ticker"] for t in again["trades"]] == ["VUSA.SW", "AAPL"]
    assert holdings(client, ids) == {}
    assert client.get("/api/v1/users/me/ticker-mappings").json() == []


def test_remap_errors(client: TestClient, ids: tuple[int, int]) -> None:
    body = t212(client, ids).json()

    assert client.post(remap_url(ids, "nope"), json={}).status_code == 404
    bad = client.post(remap_url(ids, body["import_id"]), json={"mappings": {"NOPE": "X"}})
    assert bad.status_code == 422


def test_the_rest_of_a_partly_imported_file_is_previewed_again(
    client: TestClient, ids: tuple[int, int]
) -> None:
    first = preview(client, ids).json()
    client.post(commit_url(ids, first["import_id"]), json={"tickers": ["MSFT"]})

    again = preview(client, ids)

    assert again.status_code == 200
    body = again.json()
    assert [p["ticker"] for p in body["positions"]] == ["AAPL"]
    assert body["already_imported"] == ["MSFT"]
    client.post(commit_url(ids, body["import_id"]), json={})
    assert holdings(client, ids) == {"AAPL": (2, 100), "MSFT": (1, 50)}


def test_a_file_with_every_ticker_imported_is_conflict(
    client: TestClient, ids: tuple[int, int]
) -> None:
    client.post(commit_url(ids, preview(client, ids).json()["import_id"]), json={})

    assert preview(client, ids).status_code == 409
