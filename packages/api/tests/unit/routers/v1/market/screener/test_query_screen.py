"""Screening instruments: paging, scope and defaults."""

from typing import TYPE_CHECKING, Any

import pytest
from equicast.screener import ScreenerPage, ScreenerRow, ScreenFilter

from equicast_api._routers._v1._market._common import _get_screener_store

if TYPE_CHECKING:
    from fastapi.testclient import TestClient


BASE = "/api/v1/users/me/market"


class FakeStore:
    def scope_options(self) -> Any:
        from types import SimpleNamespace

        return SimpleNamespace(fields={"region": [("us", 1)]})

    def __init__(self) -> None:
        self.page = ScreenerPage((), 0)
        self.filters: list[ScreenFilter] = []
        self.lists: dict[str, Any] = {}
        self.calls: list[tuple[str, tuple[Any, ...]]] = []
        self.error: Exception | None = None
        self.in_scope: set[str] | None = None

    def query(self, screen: ScreenFilter) -> ScreenerPage:
        self.filters.append(screen)
        if self.error:
            raise self.error
        return self.page

    def scope_symbols(self, scope: Any, ready_only: bool = False) -> set[str] | None:
        return self.in_scope

    def regions(self) -> set[str]:
        return {"us"}

    def exchanges(self, instrument_type: str, region: str | None) -> list[tuple[str, int]]:
        self.calls.append(("exchanges", (instrument_type, region)))
        return self.lists.get("exchanges", [])  # type: ignore[no-any-return]

    def sectors(self, instrument_type: str) -> list[tuple[str, int]]:
        self.calls.append(("sectors", (instrument_type,)))
        return self.lists.get("sectors", [])  # type: ignore[no-any-return]

    def industries(self, instrument_type: str, sector: str | None) -> list[tuple[str, int]]:
        self.calls.append(("industries", (instrument_type, sector)))
        return self.lists.get("industries", [])  # type: ignore[no-any-return]


@pytest.fixture
def store(client: TestClient) -> FakeStore:
    fake = FakeStore()
    client.app.dependency_overrides[_get_screener_store] = lambda: fake  # type: ignore[attr-defined]
    return fake


def row(**fields: Any) -> ScreenerRow:
    base: dict[str, Any] = {
        "symbol": "AAPL",
        "name": "Apple Inc.",
        "instrument_type": "EQUITY",
        "exchange": "NMS",
        "region": "us",
        "currency": "USD",
        "price": 200.0,
        "change_percent": 1.5,
        "market_cap_usd": 3e12,
        "pe_ratio": 30.0,
        "dividend_yield": 0.5,
    }
    base.update(fields)
    return ScreenerRow(**base)


def test_a_screen_returns_the_page(client: TestClient, store: FakeStore) -> None:
    store.page = ScreenerPage((row(), row(symbol="MSFT")), 1284)
    body = client.get(f"{BASE}/screener").json()
    assert body["total"] == 1284
    assert [r["symbol"] for r in body["rows"]] == ["AAPL", "MSFT"]


def test_rows_outside_the_scope_are_marked(client: TestClient, store: FakeStore) -> None:
    store.page = ScreenerPage((row(), row(symbol="MSFT")), 2)
    store.in_scope = {"AAPL"}

    body = client.get(f"{BASE}/screener").json()

    assert [r["in_scope"] for r in body["rows"]] == [True, False]


def test_only_the_scope_is_screened_when_asked(client: TestClient, store: FakeStore) -> None:
    client.get(f"{BASE}/screener")
    client.get(f"{BASE}/screener?in_scope=true")
    plain, scoped = store.filters
    assert plain.scope is None
    assert scoped.scope is not None


def test_the_defaults(client: TestClient, store: FakeStore) -> None:
    client.get(f"{BASE}/screener")
    [screen] = store.filters
    assert screen == ScreenFilter(
        instrument_type="EQUITY", sort="market_cap", ascending=False, offset=0, size=25
    )
