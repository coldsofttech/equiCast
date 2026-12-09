"""A pie's weights and drift, and moving quantity in and out of it."""

from types import SimpleNamespace
from typing import TYPE_CHECKING, Any

import pytest
from equicast.errors import MarketDataError

if TYPE_CHECKING:
    from fastapi.testclient import TestClient


Ids = tuple[int, int, int]


@pytest.fixture
def ids(client: TestClient, make_user) -> Ids:  # type: ignore[no-untyped-def]
    user = make_user()
    base = "/api/v1/users/me/accounts"
    account = client.post(base, json={"name": "ISA", "account_type": "ISA"}).json()
    pie = client.post(f"{base}/{account['id']}/pies", json={"name": "Tech"}).json()
    return int(user.id), int(account["id"]), int(pie["id"])


def pies_url(ids: Ids) -> str:
    return f"/api/v1/users/me/accounts/{ids[1]}/pies"


def pie_url(ids: Ids, suffix: str = "") -> str:
    return f"{pies_url(ids)}/{ids[2]}{suffix}"


def allocate(client: TestClient, ids: Ids, *pairs: tuple[str, float]) -> None:
    body = {"allocations": [{"symbol": s, "target_pct": p} for s, p in pairs]}
    assert client.put(pie_url(ids, "/holdings"), json=body).status_code == 200


def hold(client: TestClient, ids: Ids, ticker: str, quantity: float) -> None:
    response = client.post(
        f"/api/v1/users/me/accounts/{ids[1]}/holdings",
        json={"ticker": ticker, "quantity": quantity, "average_price": 10},
    )
    assert response.status_code == 201


def move(client: TestClient, ids: Ids, action: str, symbol: str, percent: float) -> Any:
    return client.post(pie_url(ids, f"/{action}"), json={"symbol": symbol, "percent": percent})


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
    market.results["quote"] = SimpleNamespace(price=20.0, currency="")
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


def test_a_partial_import_then_export_moves_quantity(client: TestClient, ids: Ids) -> None:
    hold(client, ids, "AAPL", 4)
    allocate(client, ids, ("AAPL", 100))
    rows = move(client, ids, "import", "aapl", 25).json()
    assert (rows[0]["quantity"], rows[0]["average_price"]) == (1.0, 10.0)
    rows = move(client, ids, "export", "AAPL", 100).json()
    assert (rows[0]["quantity"], rows[0]["target_pct"]) == (0.0, 100.0)
    account = client.get(f"/api/v1/users/me/accounts/{ids[1]}/holdings").json()
    assert account[0]["quantity"] == 4.0


def test_importing_a_new_symbol_starts_at_zero_target(client: TestClient, ids: Ids) -> None:
    hold(client, ids, "AAPL", 4)
    (row,) = move(client, ids, "import", "AAPL", 100).json()
    assert row["target_pct"] == 0.0


@pytest.mark.parametrize("action", ["import", "export"])
def test_moving_an_unheld_symbol_is_404(client: TestClient, ids: Ids, action: str) -> None:
    assert move(client, ids, action, "AAPL", 50).status_code == 404


@pytest.mark.parametrize("percent", [0, -1, 100.5])
@pytest.mark.parametrize("action", ["import", "export"])
def test_a_bad_percentage_is_422(client: TestClient, ids: Ids, action: str, percent: float) -> None:
    hold(client, ids, "AAPL", 4)
    assert move(client, ids, action, "AAPL", percent).status_code == 422


def test_moving_nothing_is_422(client: TestClient, ids: Ids) -> None:
    hold(client, ids, "AAPL", 0)
    assert move(client, ids, "import", "AAPL", 100).status_code == 422
