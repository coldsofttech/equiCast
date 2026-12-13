"""Tests for an instrument's risk level."""

from datetime import date, timedelta
from typing import Any

from equicast.errors import MarketDataError
from equicast.market import InstrumentDetails, PriceBar
from equicast.models import InstrumentStats
from fastapi.testclient import TestClient

BASE = "/api/v1/users/me/market/instruments"


def _weeks(count: int = 120) -> list[PriceBar]:
    start = date(2024, 1, 5)
    closes = [100.0 + (n % 2) * 3 for n in range(count)]
    return [
        PriceBar(start + timedelta(weeks=n), close, close, close, close, 0)
        for n, close in enumerate(closes)
    ]


def _known(market: Any) -> None:
    market.results["details"] = InstrumentDetails("AAPL", "Apple", quote_type="EQUITY")


def test_risk_has_a_level_and_its_figures(client: TestClient, market: Any) -> None:
    _known(market)
    market.results["history"] = _weeks()
    market.results["stats"] = InstrumentStats(beta=1.2)
    body = client.get(f"{BASE}/AAPL/risk").json()
    assert body["level"] in range(1, 8)
    assert body["description"]
    assert body["beta"] == 1.2
    assert body["type_label"] == "Individual shares"
    assert (body["lowest_level"], body["highest_level"]) == (4, 7)
    assert body["window"]["start"] < body["window"]["end"]
    assert not body["limited_data"]


def test_not_rated_is_an_answer(client: TestClient, market: Any) -> None:
    market.results["details"] = InstrumentDetails("EURUSD=X", quote_type="CURRENCY")
    response = client.get(f"{BASE}/EURUSD=X/risk")
    body = response.json()
    assert response.status_code == 200
    assert (body["level"], body["description"], body["reason"]) == (None, None, "no_history")


def test_unknown_instrument_is_not_found(client: TestClient) -> None:
    assert client.get(f"{BASE}/NOPE/risk").status_code == 404


def test_vendor_failure_is_a_bad_gateway(client: TestClient, market: Any) -> None:
    _known(market)
    market.results["history"] = MarketDataError("down")
    assert client.get(f"{BASE}/AAPL/risk").status_code == 502


def test_stats_include_the_risk(client: TestClient, market: Any) -> None:
    _known(market)
    market.results["history"] = _weeks()
    market.results["stats"] = InstrumentStats(currency="USD")
    assert client.get(f"{BASE}/AAPL/stats").json()["risk"]["level"] in range(1, 8)


def test_stats_survive_a_missing_history(client: TestClient, market: Any) -> None:
    _known(market)
    market.results["history"] = MarketDataError("down")
    market.results["stats"] = InstrumentStats(currency="USD")
    response = client.get(f"{BASE}/AAPL/stats")
    assert response.status_code == 200
    assert response.json()["risk"] is None
