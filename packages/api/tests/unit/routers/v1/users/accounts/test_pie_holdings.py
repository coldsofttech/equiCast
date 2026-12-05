from types import SimpleNamespace
from typing import Any

import pytest
from equicast_market import MarketDataError
from fastapi.testclient import TestClient

from equicast_api.routers.v1.users.accounts import pies as module

Ids = tuple[int, int, int]


@pytest.fixture
def ids(client: TestClient, make_user) -> Ids:  # type: ignore[no-untyped-def]
    user = make_user()
    base = f"/api/v1/users/{user.id}/accounts"
    account = client.post(base, json={"name": "ISA", "account_type": "ISA"}).json()
    pie = client.post(f"{base}/{account['id']}/pies", json={"name": "Tech"}).json()
    return int(user.id), int(account["id"]), int(pie["id"])


def pies_url(ids: Ids) -> str:
    return f"/api/v1/users/{ids[0]}/accounts/{ids[1]}/pies"


def pie_url(ids: Ids, suffix: str = "") -> str:
    return f"{pies_url(ids)}/{ids[2]}{suffix}"


def allocate(client: TestClient, ids: Ids, *pairs: tuple[str, float]) -> None:
    body = {"allocations": [{"symbol": s, "target_pct": p} for s, p in pairs]}
    assert client.put(pie_url(ids, "/holdings"), json=body).status_code == 200


def hold(client: TestClient, ids: Ids, ticker: str, quantity: float) -> None:
    response = client.post(
        f"/api/v1/users/{ids[0]}/accounts/{ids[1]}/holdings",
        json={"ticker": ticker, "quantity": quantity, "average_price": 10},
    )
    assert response.status_code == 201


def move(client: TestClient, ids: Ids, action: str, symbol: str, percent: float) -> Any:
    return client.post(pie_url(ids, f"/{action}"), json={"symbol": symbol, "percent": percent})


# --- update and delete --------------------------------------------------------------------------


def test_a_pie_is_updated_partially(client: TestClient, ids: Ids) -> None:
    client.patch(pie_url(ids), json={"description": "Big tech", "icon": "bs:BsBank"})
    body = client.patch(pie_url(ids), json={"name": "Energy"}).json()
    assert (body["name"], body["description"], body["icon"]) == ("Energy", "Big tech", "bs:BsBank")


def test_updating_to_another_pies_name_is_409(client: TestClient, ids: Ids) -> None:
    client.post(pies_url(ids), json={"name": "Energy"})
    assert client.patch(pie_url(ids), json={"name": "ENERGY"}).status_code == 409


@pytest.mark.parametrize("body", [{"name": ""}, {"name": "n" * 101}, {"icon": "i" * 101}])
def test_invalid_details_are_422(client: TestClient, ids: Ids, body: dict[str, str]) -> None:
    assert client.patch(pie_url(ids), json=body).status_code == 422


def test_an_unknown_pie_is_404(client: TestClient, ids: Ids) -> None:
    missing = f"{pies_url(ids)}/9999"
    assert client.patch(missing, json={"name": "x"}).status_code == 404
    assert client.delete(missing).status_code == 404
    assert client.get(f"{missing}/holdings").status_code == 404
    assert client.put(f"{missing}/holdings", json={"allocations": []}).status_code == 404


def test_an_empty_pie_is_deleted(client: TestClient, ids: Ids) -> None:
    assert client.delete(pie_url(ids)).status_code == 204
    assert client.get(pies_url(ids)).json() == []


def test_a_pie_with_quantity_is_409_and_kept(client: TestClient, ids: Ids) -> None:
    hold(client, ids, "AAPL", 2)
    allocate(client, ids, ("AAPL", 100))
    move(client, ids, "import", "AAPL", 100)
    assert client.delete(pie_url(ids)).status_code == 409
    assert len(client.get(pies_url(ids)).json()) == 1


# --- holdings -----------------------------------------------------------------------------------


def test_a_new_pie_has_no_holdings(client: TestClient, ids: Ids) -> None:
    assert client.get(pie_url(ids, "/holdings")).json() == []


def test_allocations_are_replaced_as_one_set(client: TestClient, ids: Ids) -> None:
    allocate(client, ids, ("aapl", 60), ("MSFT", 40))
    allocate(client, ids, ("AAPL", 33.33), ("MSFT", 33.33), ("NVDA", 33.34))
    rows = client.get(pie_url(ids, "/holdings")).json()
    assert [(r["symbol"], r["target_pct"]) for r in rows] == [
        ("AAPL", 33.33),
        ("MSFT", 33.33),
        ("NVDA", 33.34),
    ]


@pytest.mark.parametrize(
    "allocations",
    [
        [{"symbol": "A", "target_pct": 60}],
        [{"symbol": "A", "target_pct": 50}, {"symbol": "a", "target_pct": 50}],
        [{"symbol": "A", "target_pct": 99.999}, {"symbol": "B", "target_pct": 0.001}],
        [{"symbol": "A", "target_pct": 0}, {"symbol": "B", "target_pct": 100}],
        [{"symbol": "A", "target_pct": 101}],
        [{"symbol": " ", "target_pct": 100}],
    ],
)
def test_an_invalid_set_is_422_and_stores_nothing(
    client: TestClient, ids: Ids, allocations: list[dict[str, object]]
) -> None:
    allocate(client, ids, ("KEEP", 100))
    response = client.put(pie_url(ids, "/holdings"), json={"allocations": allocations})
    assert response.status_code == 422
    assert [r["symbol"] for r in client.get(pie_url(ids, "/holdings")).json()] == ["KEEP"]


def test_an_empty_set_empties_the_pie(client: TestClient, ids: Ids) -> None:
    allocate(client, ids, ("AAPL", 100))
    response = client.put(pie_url(ids, "/holdings"), json={"allocations": []})
    assert (response.status_code, response.json()) == (200, [])


def test_dropping_a_symbol_with_quantity_is_409(client: TestClient, ids: Ids) -> None:
    hold(client, ids, "AAPL", 2)
    allocate(client, ids, ("AAPL", 50), ("MSFT", 50))
    move(client, ids, "import", "AAPL", 100)
    response = client.put(
        pie_url(ids, "/holdings"), json={"allocations": [{"symbol": "MSFT", "target_pct": 100}]}
    )
    assert response.status_code == 409


def test_actual_weight_and_drift_use_the_latest_quote(
    client: TestClient,
    ids: Ids,
    market: Any,
) -> None:
    market.results["quote"] = SimpleNamespace(price=20.0)
    hold(client, ids, "AAPL", 2)
    allocate(client, ids, ("AAPL", 60), ("MSFT", 40))
    move(client, ids, "import", "AAPL", 100)
    rows = {r["symbol"]: r for r in client.get(pie_url(ids, "/holdings")).json()}
    assert (rows["AAPL"]["price"], rows["AAPL"]["value"]) == (20.0, 40.0)
    assert (rows["AAPL"]["actual_pct"], rows["AAPL"]["drift_pct"]) == (100.0, 40.0)
    assert (rows["MSFT"]["value"], rows["MSFT"]["drift_pct"]) == (0.0, -40.0)


@pytest.mark.parametrize("answer", [None, MarketDataError("down"), ValueError("bad")])
def test_an_unknown_price_gives_null_value_weight_and_drift(
    client: TestClient, ids: Ids, market: Any, answer: object
) -> None:
    market.results["quote"] = answer
    hold(client, ids, "AAPL", 2)
    allocate(client, ids, ("AAPL", 100))
    move(client, ids, "import", "AAPL", 100)
    (row,) = client.get(pie_url(ids, "/holdings")).json()
    assert (row["price"], row["value"], row["actual_pct"], row["drift_pct"]) == (None,) * 4
    assert row["quantity"] == 2


# --- import and export --------------------------------------------------------------------------


def test_a_partial_import_then_export_moves_quantity(client: TestClient, ids: Ids) -> None:
    hold(client, ids, "AAPL", 4)
    allocate(client, ids, ("AAPL", 100))
    rows = move(client, ids, "import", "aapl", 25).json()
    assert (rows[0]["quantity"], rows[0]["average_price"]) == (1.0, 10.0)
    rows = move(client, ids, "export", "AAPL", 100).json()
    assert (rows[0]["quantity"], rows[0]["target_pct"]) == (0.0, 100.0)
    account = client.get(f"/api/v1/users/{ids[0]}/accounts/{ids[1]}/holdings").json()
    assert account[0]["quantity"] == 4.0


def test_importing_a_new_symbol_starts_at_zero_target(client: TestClient, ids: Ids) -> None:
    hold(client, ids, "AAPL", 4)
    (row,) = move(client, ids, "import", "AAPL", 100).json()
    assert row["target_pct"] == 0.0


@pytest.mark.parametrize("action", ["import", "export"])
def test_moving_an_unheld_symbol_is_404(client: TestClient, ids: Ids, action: str) -> None:
    assert move(client, ids, action, "AAPL", 50).status_code == 404


@pytest.mark.parametrize("percent", [0, -1, 100.5, 33.333])
@pytest.mark.parametrize("action", ["import", "export"])
def test_a_bad_percentage_is_422(client: TestClient, ids: Ids, action: str, percent: float) -> None:
    assert move(client, ids, action, "AAPL", percent).status_code == 422


def test_moving_nothing_is_422(client: TestClient, ids: Ids) -> None:
    hold(client, ids, "AAPL", 0)
    assert move(client, ids, "import", "AAPL", 100).status_code == 422


# --- helpers ------------------------------------------------------------------------------------


def test_the_price_source_reads_the_quote_price() -> None:
    class Market:
        def quote(self, symbol: str) -> object:
            return SimpleNamespace(price=1.5)

    assert module._price_of(Market())("AAPL") == 1.5  # type: ignore[arg-type]
