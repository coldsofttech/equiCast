import threading
import time
from collections.abc import Callable
from pathlib import Path
from urllib.parse import parse_qs, urlsplit

import pytest
from equicast.market import Snapshot
from equicast.screener import Listing, Scope, ScreenerStore, ScreenerSync
from fastapi.testclient import TestClient

from equicast_api._main import create_app
from equicast_api._routers._v1._market._common import (
    _get_scope,
    _get_screener_store,
    _get_screener_sync,
)

BASE = "/api/v1/users/me/market"
APPLE = Listing("AAPL", "Apple Inc.", "EQUITY", "NMS", "us", "USD")
SHELL = Listing("SHEL.L", "Shell plc", "EQUITY", "LSE", "gb", "GBP")
VWRL = Listing("VWRL.L", "Vanguard FTSE All-World UCITS ETF", "ETF", "LSE", "gb", "GBP")
LISTINGS = [APPLE, SHELL, VWRL]
QUOTES = {
    "AAPL": Snapshot("AAPL", currency="USD", price=200.0, change_percent=1.5, market_cap=3e12),
    "SHEL.L": Snapshot("SHEL.L", currency="GBP", price=27.0, change_percent=-0.4, market_cap=2e11),
    "VWRL.L": Snapshot("VWRL.L", currency="GBP", price=130.0, market_cap=9e10),
    "GBPUSD=X": Snapshot("GBPUSD=X", currency="USD", price=1.25),
}


def _fake(symbols: list[str]) -> list[Snapshot]:
    return [QUOTES[symbol] for symbol in symbols if symbol in QUOTES]


def _client(
    snapshots: Callable[[list[str]], list[Snapshot]], store: ScreenerStore
) -> tuple[TestClient, ScreenerSync]:
    sync = ScreenerSync(store, snapshots, lambda: LISTINGS)
    app = create_app()
    app.dependency_overrides[_get_screener_store] = lambda: store
    app.dependency_overrides[_get_screener_sync] = lambda: sync
    app.dependency_overrides[_get_scope] = lambda: Scope(everything=True)
    return TestClient(app), sync


@pytest.fixture
def store(tmp_path: Path) -> ScreenerStore:
    return ScreenerStore(tmp_path / "screener.db")


@pytest.fixture
def client(store: ScreenerStore) -> TestClient:
    return _client(_fake, store)[0]


@pytest.fixture
def filled(store: ScreenerStore) -> TestClient:
    client, sync = _client(_fake, store)
    assert sync.run() is True
    return client


def test_a_screen_with_no_data_is_empty(client: TestClient) -> None:
    assert client.get(f"{BASE}/screener").json() == {"rows": [], "total": 0}


def test_a_screen_lists_matches_by_size(filled: TestClient) -> None:
    body = filled.get(f"{BASE}/screener", params={"type": "EQUITY"}).json()

    assert body["total"] == 2
    assert [row["symbol"] for row in body["rows"]] == ["AAPL", "SHEL.L"]
    assert body["rows"][1]["market_cap_usd"] == pytest.approx(2e11 * 1.25)


def test_a_screen_filters_by_type_region_exchange_and_text(filled: TestClient) -> None:
    def symbols(**params: str) -> list[str]:
        body = filled.get(f"{BASE}/screener", params=params).json()
        return [row["symbol"] for row in body["rows"]]

    assert symbols(type="ETF") == ["VWRL.L"]
    assert symbols(type="EQUITY", region="gb") == ["SHEL.L"]
    assert symbols(type="EQUITY", exchange="NMS") == ["AAPL"]
    assert symbols(type="EQUITY", q="shell") == ["SHEL.L"]
    assert symbols(type="EQUITY", change_min="0") == ["AAPL"]


@pytest.mark.parametrize(
    "params",
    [
        {"type": "BOND"},
        {"sort": "colour"},
        {"size": "0"},
        {"size": "1000"},
        {"price_min": "5", "price_max": "1"},
    ],
)
def test_an_invalid_screen_is_422(client: TestClient, params: dict[str, str]) -> None:
    assert client.get(f"{BASE}/screener", params=params).status_code == 422


def test_exchanges_are_listed_for_a_type(filled: TestClient) -> None:
    everywhere = filled.get(f"{BASE}/screener/exchanges", params={"type": "EQUITY"}).json()
    in_us = filled.get(f"{BASE}/screener/exchanges", params={"type": "EQUITY", "region": "us"})

    assert everywhere == [{"code": "LSE", "count": 1}, {"code": "NMS", "count": 1}]
    assert in_us.json() == [{"code": "NMS", "count": 1}]


def test_the_status_starts_idle_and_daily(client: TestClient) -> None:
    body = client.get(f"{BASE}/screener/status").json()

    assert body["state"] == "idle"
    assert body["refresh_mode"] == "daily"
    assert body["last_completed"] is None


def test_a_refresh_can_be_started_and_finishes(client: TestClient) -> None:
    assert client.post(f"{BASE}/screener/refresh").status_code == 202

    body = {}
    for _ in range(200):
        body = client.get(f"{BASE}/screener/status").json()
        if body["state"] == "idle" and body["last_completed"]:
            break
        time.sleep(0.05)

    assert body["ready"] == 3
    assert client.get(f"{BASE}/screener", params={"type": "ETF"}).json()["total"] == 1


def test_a_second_refresh_while_one_runs_is_409(store: ScreenerStore) -> None:
    release = threading.Event()

    def slow(symbols: list[str]) -> list[Snapshot]:
        release.wait(5)
        return _fake(symbols)

    client, sync = _client(slow, store)
    try:
        assert client.post(f"{BASE}/screener/refresh").status_code == 202
        assert client.post(f"{BASE}/screener/refresh").status_code == 409
        assert client.get(f"{BASE}/screener/status").json()["state"] == "running"
    finally:
        release.set()
        sync.stop()


def test_the_refresh_mode_can_be_chosen(client: TestClient) -> None:
    assert client.put(f"{BASE}/screener/refresh-mode", json={"mode": "weekly"}).status_code == 204
    assert client.get(f"{BASE}/screener/status").json()["refresh_mode"] == "weekly"
    assert client.put(f"{BASE}/screener/refresh-mode", json={"mode": "hourly"}).status_code == 422


def test_the_ticker_request_is_a_prefilled_issue(client: TestClient) -> None:
    body = client.get(f"{BASE}/ticker-request", params={"q": "vwrl.l", "type": "ETF"}).json()
    query = parse_qs(urlsplit(body["url"]).query)

    assert query["title"] == ["[Ticker] VWRL.L: missing ticker"]
    assert query["labels"] == ["ticker-missing"]
    assert "| Type | ETF |" in query["body"][0]


def test_a_blank_ticker_request_is_422(client: TestClient) -> None:
    assert client.get(f"{BASE}/ticker-request", params={"q": "  "}).status_code == 422
