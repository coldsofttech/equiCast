"""The Screener's filters, and the screens it refuses."""

from typing import TYPE_CHECKING, Any

import pytest
from equicast.errors import ScreenerInputError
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


def test_every_filter_is_passed_on(client: TestClient, store: FakeStore) -> None:
    client.get(
        f"{BASE}/screener",
        params={
            "type": "ETF",
            "region": "GB",
            "exchange": "LSE",
            "sector": "Technology",
            "industry": "Software",
            "q": "  vanguard ",
            "include_duplicates": "true",
            "market_cap_min": 1,
            "market_cap_max": 2,
            "price_min": 3,
            "price_max": 4,
            "pe_max": 5,
            "dividend_yield_min": 6,
            "cagr_min": 7,
            "change_min": -1,
            "change_max": 8,
            "sort": "price",
            "ascending": "true",
            "offset": 50,
            "size": 10,
        },
    )
    [screen] = store.filters
    assert screen == ScreenFilter(
        instrument_type="ETF",
        region="gb",
        exchange="LSE",
        sector="Technology",
        industry="Software",
        text="vanguard",
        include_duplicates=True,
        market_cap_min=1,
        market_cap_max=2,
        price_min=3,
        price_max=4,
        pe_max=5,
        dividend_yield_min=6,
        cagr_min=7,
        change_min=-1,
        change_max=8,
        sort="price",
        ascending=True,
        offset=50,
        size=10,
    )


def test_blank_text_filters_are_dropped(client: TestClient, store: FakeStore) -> None:
    client.get(
        f"{BASE}/screener",
        params={"region": "", "exchange": "", "sector": "", "industry": "", "q": "   "},
    )
    [screen] = store.filters
    assert (screen.region, screen.exchange, screen.sector, screen.industry, screen.text) == (
        None,
    ) * 5


@pytest.mark.parametrize(
    "kind", ["EQUITY", "ETF", "MUTUALFUND", "INDEX", "CURRENCY", "FUTURE", "CRYPTOCURRENCY"]
)
def test_every_known_type_is_accepted(client: TestClient, store: FakeStore, kind: str) -> None:
    assert client.get(f"{BASE}/screener", params={"type": kind}).status_code == 200


@pytest.mark.parametrize("sort", ["market_cap", "price", "change", "cagr", "symbol", "name"])
def test_every_known_sort_is_accepted(client: TestClient, store: FakeStore, sort: str) -> None:
    assert client.get(f"{BASE}/screener", params={"sort": sort}).status_code == 200


@pytest.mark.parametrize(
    "params",
    [
        {"type": "BOND"},
        {"type": "etf"},
        {"sort": "colour"},
        {"size": 0},
        {"size": 101},
        {"offset": -1},
        {"offset": 100_001},
        {"market_cap_min": -1},
        {"price_min": -1},
        {"pe_max": 0},
        {"pe_max": -3},
        {"dividend_yield_min": -1},
        {"region": "r" * 21},
        {"exchange": "e" * 21},
        {"sector": "s" * 101},
        {"q": "q" * 51},
        {"price_min": "abc"},
    ],
)
def test_an_invalid_screen_is_422_without_asking_the_store(
    client: TestClient, store: FakeStore, params: dict[str, Any]
) -> None:
    assert client.get(f"{BASE}/screener", params=params).status_code == 422
    assert store.filters == []


def test_a_screen_the_store_refuses_is_422(client: TestClient, store: FakeStore) -> None:
    store.error = ScreenerInputError("price_min must not be above price_max")
    response = client.get(f"{BASE}/screener", params={"price_min": 5, "price_max": 1})
    assert response.status_code == 422
    assert response.json()["detail"] == "price_min must not be above price_max"
