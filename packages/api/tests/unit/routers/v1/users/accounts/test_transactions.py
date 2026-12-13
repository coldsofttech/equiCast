from types import SimpleNamespace

import pytest
from fastapi.testclient import TestClient


@pytest.fixture
def base(client: TestClient, make_user) -> str:  # type: ignore[no-untyped-def]
    make_user()
    account = client.post(
        "/api/v1/users/me/accounts", json={"name": "ISA", "account_type": "ISA"}
    ).json()
    root = f"/api/v1/users/me/accounts/{account['id']}/holdings"
    client.post(root, json={"ticker": "AAPL", "quantity": 10, "average_price": 100})
    return f"{root}/AAPL/transactions"


TRADE = {"trade_date": "2024-01-02", "side": "BUY", "quantity": 10, "price": 200}


def test_a_holding_without_trades_lists_its_position_as_one_buy(
    client: TestClient, base: str
) -> None:
    body = client.get(base).json()
    assert body["total"] == 1
    assert body["items"][0]["opening"] is True
    assert body["items"][0]["total_value"] == 1000


def test_a_trade_is_added_changed_and_deleted(client: TestClient, base: str) -> None:
    created = client.post(base, json=TRADE)
    assert created.status_code == 201
    trade_id = created.json()["id"]
    assert client.get(base).json()["total"] == 2
    changed = client.put(f"{base}/{trade_id}", json={**TRADE, "price": 300})
    assert changed.status_code == 200
    edited = next(i for i in client.get(base).json()["items"] if i["id"] == trade_id)
    assert edited["original"]["price"] == 200
    assert client.delete(f"{base}/{trade_id}").status_code == 204
    assert client.get(base).json()["total"] == 1


def test_a_sell_of_shares_not_held_is_refused(client: TestClient, base: str) -> None:
    response = client.post(base, json={**TRADE, "side": "SELL", "quantity": 11})
    assert response.status_code == 422


def test_an_unknown_trade_is_not_found(client: TestClient, base: str) -> None:
    assert client.delete(f"{base}/999").status_code == 404


def test_a_page_is_limited(client: TestClient, base: str) -> None:
    for day in range(1, 7):
        client.post(base, json={**TRADE, "trade_date": f"2024-02-0{day}"})
    body = client.get(f"{base}?page=2&size=5").json()
    assert (body["total"], len(body["items"])) == (7, 2)


def test_a_price_in_pence_is_kept_in_pounds(client: TestClient, base: str, market) -> None:  # type: ignore[no-untyped-def]
    market.results["quote"] = SimpleNamespace(price=402.2, currency="GBp")
    root = base.replace("/AAPL/transactions", "")
    client.post(root, json={"ticker": "BARC.L", "quantity": 15, "average_price": 4.13})
    trades = f"{root}/BARC.L/transactions"
    trade = {**TRADE, "quantity": 15, "price": 413}
    trade_id = client.post(trades, json=trade).json()["id"]

    added = next(i for i in client.get(trades).json()["items"] if i["id"] == trade_id)
    assert (added["price"], added["currency"]) == (413, "GBp")
    assert added["cost_price"] == pytest.approx(4.13)

    client.put(f"{trades}/{trade_id}", json={**trade, "price": 420})
    edited = next(i for i in client.get(trades).json()["items"] if i["id"] == trade_id)
    assert edited["cost_price"] == pytest.approx(4.2)


def test_a_trade_is_moved_into_a_pie(client: TestClient, base: str) -> None:
    account = base.split("/holdings")[0]
    pie = client.post(f"{account}/pies", json={"name": "Core"}).json()["id"]
    trade_id = client.post(base, json=TRADE).json()["id"]

    assert client.put(f"{base}/{trade_id}", json={**TRADE, "pie_id": pie}).status_code == 200
    moved = next(i for i in client.get(base).json()["items"] if i["id"] == trade_id)
    assert moved["pie_id"] == pie
    holding = client.get(f"{account}/holdings").json()[0]
    assert holding["quantity"] == 10

    client.put(f"{base}/{trade_id}", json=TRADE)
    kept = next(i for i in client.get(base).json()["items"] if i["id"] == trade_id)
    assert kept["pie_id"] == pie


def test_a_trade_on_an_account_without_the_holding_creates_it(
    client: TestClient, base: str
) -> None:
    root = base.replace("/AAPL/transactions", "")
    client.post(f"{root}/MSFT/transactions", json=TRADE)
    held = {h["ticker"]: h["quantity"] for h in client.get(root).json()}
    assert held["MSFT"] == 10
