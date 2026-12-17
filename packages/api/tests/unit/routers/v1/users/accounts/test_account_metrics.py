"""GET /users/me/accounts/{id}/metrics and /metrics/details, from stored prices."""

import pytest
from equicast.market import Quote
from fastapi.testclient import TestClient

from tests.unit.conftest import FakeLive

HOLDING = {"ticker": "aapl", "quantity": 2.0, "average_price": 100.0}


@pytest.fixture
def account_id(client: TestClient, make_user) -> int:  # type: ignore[no-untyped-def]
    make_user()
    return int(
        client.post(
            "/api/v1/users/me/accounts", json={"name": "ISA", "account_type": "ISA"}
        ).json()["id"]
    )


def url(account_id: int, tail: str = "/metrics") -> str:
    return f"/api/v1/users/me/accounts/{account_id}{tail}"


def hold(client: TestClient, account_id: int, **holding: object) -> None:
    body = {**HOLDING, **holding}
    assert client.post(url(account_id, "/holdings"), json=body).status_code == 201


def test_an_empty_account_has_zero_figures(client: TestClient, account_id: int) -> None:
    assert client.get(url(account_id)).json() == {
        "value": 0,
        "invested": 0,
        "profit": 0,
        "profit_pct": 0,
        "holdings_count": 0,
        "income": 0,
        "unpriced_count": 0,
    }


def test_a_stored_price_values_the_holding(
    client: TestClient, account_id: int, live: FakeLive
) -> None:
    hold(client, account_id)
    live.answer = (Quote(120.0, 110.0, "GBP"), None)
    body = client.get(url(account_id)).json()
    assert (body["value"], body["invested"], body["profit"]) == (240.0, 200.0, 40.0)
    assert (body["profit_pct"], body["holdings_count"], body["unpriced_count"]) == (20.0, 1, 0)


def test_without_a_price_it_answers_at_cost_and_does_not_ask_the_vendor(
    client: TestClient, account_id: int, live: FakeLive, market: object
) -> None:
    hold(client, account_id)
    body = client.get(url(account_id)).json()
    assert (body["value"], body["profit"], body["unpriced_count"]) == (200.0, 0.0, 1)
    assert live.calls  # the symbol is now watched, so the background refresh will price it


def test_details_count_pies_and_direct_holdings(
    client: TestClient, account_id: int, live: FakeLive
) -> None:
    hold(client, account_id)
    live.answer = (Quote(120.0, 110.0, "GBP"), None)
    body = client.get(url(account_id, "/metrics/details")).json()
    assert (body["pies_count"], body["direct_count"]) == (0, 1)
    assert body["best"] == {"name": "AAPL", "pct": 20.0}
    assert body["worst"] is None  # one holding has no "worst"
    assert (body["best_pie"], body["worst_pie"]) == (None, None)
    assert body["top_weight"] == {"name": "AAPL", "pct": 100.0}
    assert (body["realised"], body["unrealised"], body["unpriced_count"]) == (0.0, 40.0, 0)


def test_details_leave_an_unpriced_holding_out_of_best_and_worst(
    client: TestClient, account_id: int, live: FakeLive
) -> None:
    hold(client, account_id)
    body = client.get(url(account_id, "/metrics/details")).json()
    assert (body["best"], body["worst"], body["top_weight"]) == (None, None, None)
    assert body["unpriced_count"] == 1


@pytest.mark.parametrize("tail", ["/metrics", "/metrics/details"])
def test_an_unknown_account_is_404(client: TestClient, account_id: int, tail: str) -> None:
    assert client.get(url(999, tail)).status_code == 404


@pytest.mark.parametrize("tail", ["/metrics", "/metrics/details"])
def test_signed_out_is_401(client: TestClient, tail: str) -> None:
    assert client.get(url(1, tail)).status_code == 401
