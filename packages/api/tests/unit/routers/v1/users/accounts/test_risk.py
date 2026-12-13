"""Tests for the risk level of a pie and an account."""

from datetime import date, timedelta
from types import SimpleNamespace
from typing import Any

import equicast.risk
import pytest
from equicast import EquiCast
from equicast.market import InstrumentDetails, PriceBar, Snapshot
from fastapi.testclient import TestClient

BASE = "/api/v1/users/me/accounts"


def _weeks() -> list[PriceBar]:
    start = date(2024, 1, 5)
    closes = [100.0 + (n % 2) * 3 for n in range(120)]
    return [
        PriceBar(start + timedelta(weeks=n), close, close, close, close, 0)
        for n, close in enumerate(closes)
    ]


@pytest.fixture
def ids(client: TestClient, make_user, equicast: EquiCast) -> tuple[int, int]:  # type: ignore[no-untyped-def]
    make_user()
    account = client.post(BASE, json={"name": "ISA", "account_type": "ISA"}).json()
    pie = client.post(f"{BASE}/{account['id']}/pies", json={"name": "Tech"}).json()
    session = equicast.login("alice", "correct horse")
    session.transactions.add(account["id"], "AAPL", "2026-01-02", "BUY", 2, 10, None, pie["id"])
    return int(account["id"]), int(pie["id"])


def _priced(market: Any, currency: str = "") -> None:
    market.results["quote"] = SimpleNamespace(price=7.0, currency="")
    market.results["details"] = InstrumentDetails("AAPL", "Apple", quote_type="EQUITY")
    market.results["snapshots"] = [Snapshot("AAPL", currency=currency)]
    market.results["history"] = _weeks()


@pytest.mark.parametrize("path", ["{0}/risk", "{0}/pies/{1}/risk"])
def test_free_answer_has_one_level(
    client: TestClient, ids: tuple[int, int], market: Any, path: str
) -> None:
    _priced(market)
    body = client.get(f"{BASE}/{path.format(*ids)}").json()
    assert body["level"] in range(1, 8)
    assert (body["total"], body["coverage"], body["unrated"]) == (14.0, 100.0, [])
    assert body["pro_locked"]
    assert (body["composition"], body["contributors"]) == (None, None)


def test_pro_fields_come_from_the_addon(
    client: TestClient,
    ids: tuple[int, int],
    market: Any,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    _priced(market)
    data = {
        "composition": [{"level": 5, "value": 14.0, "share": 100.0}],
        "contributors": [{"symbol": "AAPL", "level": 5, "weight": 100.0, "contribution": 100.0}],
    }
    monkeypatch.setattr(equicast.risk, "risk_insights", lambda found: data)
    body = client.get(f"{BASE}/{ids[0]}/risk").json()
    assert not body["pro_locked"]
    assert body["composition"][0] == {
        "level": 5,
        "name": "Elevated",
        "value": 14.0,
        "percent": 100.0,
    }
    assert body["contributors"][0]["percent"] == 100.0
    assert body["contributors"][0]["symbol"] == "AAPL"


def test_without_an_exchange_rate_the_holding_is_unrated(
    client: TestClient, ids: tuple[int, int], market: Any
) -> None:
    _priced(market, currency="JPY")
    history = _weeks()
    market.history = lambda symbol: [] if symbol.endswith("=X") else history
    body = client.get(f"{BASE}/{ids[0]}/risk").json()
    assert (body["level"], body["reason"], body["coverage"]) == (None, "low_coverage", 0)
    assert body["unrated"][0]["reason"] == "no_exchange_rate"


def test_an_empty_pie_is_not_rated(client: TestClient, ids: tuple[int, int]) -> None:
    pie = client.post(f"{BASE}/{ids[0]}/pies", json={"name": "Empty"}).json()
    response = client.get(f"{BASE}/{ids[0]}/pies/{pie['id']}/risk")
    body = response.json()
    assert response.status_code == 200
    assert (body["level"], body["reason"], body["total"]) == (None, "no_history", 0)


def test_unknown_account_is_not_found(client: TestClient, ids: tuple[int, int]) -> None:
    assert client.get(f"{BASE}/999/risk").status_code == 404
