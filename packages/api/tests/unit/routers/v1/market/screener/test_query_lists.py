"""The exchange, sector and industry lists."""

from typing import TYPE_CHECKING, Any

import pytest
from equicast.screener import ScreenerPage, ScreenFilter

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


def test_exchanges(client: TestClient, store: FakeStore) -> None:
    store.lists["exchanges"] = [("NMS", 1276), ("LSE", 12)]
    assert client.get(f"{BASE}/screener/exchanges").json() == [
        {"code": "NMS", "count": 1276},
        {"code": "LSE", "count": 12},
    ]


def test_exchanges_default_to_stocks_everywhere(client: TestClient, store: FakeStore) -> None:
    client.get(f"{BASE}/screener/exchanges")
    client.get(f"{BASE}/screener/exchanges", params={"type": "ETF", "region": "GB"})
    assert store.calls == [("exchanges", ("EQUITY", None)), ("exchanges", ("ETF", "gb"))]


def test_a_blank_region_means_every_region(client: TestClient, store: FakeStore) -> None:
    client.get(f"{BASE}/screener/exchanges", params={"region": ""})
    assert store.calls == [("exchanges", ("EQUITY", None))]


def test_exchange_types_are_checked(client: TestClient, store: FakeStore) -> None:
    assert client.get(f"{BASE}/screener/exchanges", params={"type": "BOND"}).status_code == 422
    assert client.get(f"{BASE}/screener/exchanges", params={"region": "r" * 21}).status_code == 422


def test_sectors_are_listed_for_stocks(client: TestClient, store: FakeStore) -> None:
    store.lists["sectors"] = [("Technology", 612), ("Energy", 90)]
    assert client.get(f"{BASE}/screener/sectors").json() == [
        {"name": "Technology", "count": 612},
        {"name": "Energy", "count": 90},
    ]
    assert store.calls == [("sectors", ("EQUITY",))]


def test_industries_are_listed_for_stocks_in_a_sector(client: TestClient, store: FakeStore) -> None:
    store.lists["industries"] = [("Software", 300)]
    assert client.get(f"{BASE}/screener/industries", params={"sector": "Technology"}).json() == [
        {"name": "Software", "count": 300}
    ]
    client.get(f"{BASE}/screener/industries")
    client.get(f"{BASE}/screener/industries", params={"sector": ""})
    assert store.calls == [
        ("industries", ("EQUITY", "Technology")),
        ("industries", ("EQUITY", None)),
        ("industries", ("EQUITY", None)),
    ]


def test_a_too_long_sector_is_422(client: TestClient, store: FakeStore) -> None:
    assert (
        client.get(f"{BASE}/screener/industries", params={"sector": "s" * 101}).status_code == 422
    )
