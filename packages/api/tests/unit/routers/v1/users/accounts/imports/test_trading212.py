"""Importing a Trading 212 export, remapping its symbols and importing a file in parts."""

from typing import TYPE_CHECKING, Any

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


def test_a_trading212_preview_maps_tickers_and_reports_the_rest(
    client: TestClient, ids: tuple[int, int], market: Any
) -> None:
    body = t212(client, ids).json()

    assert (body["source"], body["kind"]) == ("trading212", "trades")
    assert {i["source_ticker"]: (i["symbol"], i["match"]) for i in body["instruments"]} == {
        "VUSA": ("VUSA.L", "ticker"),
        "AAPL": ("AAPL", "ticker"),
    }
    assert body["skipped"] == {"Deposit": 1, "Stock split open": 1}
    assert [(a["ticker"], a["action"]) for a in body["corporate_actions"]] == [
        ("AAPL", "Stock split open")
    ]
    assert [t["ticker"] for t in body["trades"]] == ["VUSA.L", "AAPL"]
    # Looked up in parallel, so in no set order.
    assert sorted(market.called("quick_search")) == [("IE00B3XXRP09", 5), ("US0378331005", 5)]


def test_a_failing_market_search_leaves_the_guess(
    client: TestClient, ids: tuple[int, int], market: Any
) -> None:
    from equicast.errors import MarketDataError

    market.results["quick_search"] = MarketDataError("offline")

    body = t212(client, ids).json()

    assert {i["symbol"] for i in body["instruments"]} == {"VUSA.L", "AAPL"}


def test_a_commit_takes_chosen_symbols_and_remembers_them(
    client: TestClient, ids: tuple[int, int]
) -> None:
    content = T212.replace("GBX", "CHF")
    body = t212(client, ids, content).json()
    assert [i["symbol"] for i in body["instruments"]] == [None, "AAPL"]

    response = client.post(
        commit_url(ids, body["import_id"]), json={"mappings": {"VUSA": "VUSA.SW"}}
    )

    assert response.status_code == 200
    assert response.json()["unresolved"] == []
    assert set(holdings(client, ids)) == {"VUSA.SW", "AAPL"}
    saved = client.get("/api/v1/users/me/ticker-mappings").json()
    assert {(m["source_ticker"], m["symbol"]) for m in saved} == {
        ("VUSA", "VUSA.SW"),
        ("AAPL", "AAPL"),
    }


def test_an_unmapped_instrument_is_left_out_and_reported(
    client: TestClient, ids: tuple[int, int]
) -> None:
    body = t212(client, ids, T212.replace("GBX", "CHF")).json()

    response = client.post(commit_url(ids, body["import_id"]), json={})

    assert response.json()["unresolved"] == ["VUSA"]
    assert set(holdings(client, ids)) == {"AAPL"}


def test_a_mapping_for_a_ticker_not_in_the_file_is_refused(
    client: TestClient, ids: tuple[int, int]
) -> None:
    body = t212(client, ids).json()

    response = client.post(commit_url(ids, body["import_id"]), json={"mappings": {"NOPE": "X"}})

    assert response.status_code == 422
    assert holdings(client, ids) == {}
