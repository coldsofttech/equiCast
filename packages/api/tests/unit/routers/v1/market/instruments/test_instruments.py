"""Tests for what every instrument route shares."""

from typing import Any

import pytest
from equicast_market import (
    MarketDataError,
)
from fastapi.testclient import TestClient

BASE = "/api/v1/users/1/market/instruments"


GET_ENDPOINTS: list[tuple[str, str]] = [
    ("", "details"),
    ("/market-status", "market_open"),
    ("/cagr", "cagr"),
    ("/history", "history"),
    ("/intraday", "intraday"),
    ("/stats", "stats"),
    ("/profile", "profile"),
    ("/pressure", "pressure"),
    ("/news", "news"),
    ("/dividends", "dividends"),
    ("/events", "events"),
]


NOT_FOUND = {"", "/stats", "/profile"}


@pytest.mark.parametrize(("suffix", "method"), GET_ENDPOINTS)
def test_a_vendor_failure_is_502(client: TestClient, market: Any, suffix: str, method: str) -> None:
    market.results[method] = MarketDataError("the vendor is down")
    response = client.get(f"{BASE}/AAPL{suffix}")
    assert response.status_code == 502
    assert response.json()["detail"] == "the vendor is down"


@pytest.mark.parametrize(("suffix", "method"), GET_ENDPOINTS)
def test_a_symbol_the_search_refuses_is_422(
    client: TestClient, market: Any, suffix: str, method: str
) -> None:
    market.results[method] = ValueError("symbol must be between 1 and 20 characters")
    assert client.get(f"{BASE}/AAPL{suffix}").status_code == 422


@pytest.mark.parametrize(("suffix", "method"), GET_ENDPOINTS)
def test_a_too_long_symbol_is_422_before_the_vendor_is_asked(
    client: TestClient, market: Any, suffix: str, method: str
) -> None:
    assert client.get(f"{BASE}/{'S' * 21}{suffix}").status_code == 422
    assert market.calls == []


@pytest.mark.parametrize(("suffix", "method"), GET_ENDPOINTS)
def test_the_symbol_reaches_the_market(
    client: TestClient, market: Any, suffix: str, method: str
) -> None:
    client.get(f"{BASE}/BRK-B{suffix}")
    assert market.called(method)[0][0] == "BRK-B"


@pytest.mark.parametrize("suffix", sorted(NOT_FOUND))
def test_an_unknown_instrument_is_404(client: TestClient, suffix: str) -> None:
    response = client.get(f"{BASE}/NOPE{suffix}")
    assert response.status_code == 404
    assert response.json()["detail"] == "no instrument with this symbol"
