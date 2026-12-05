"""Tests for the Screener listing routes."""

from typing import Any

import pytest
from equicast_screener import ScreenerInputError
from equicast_screener.models import ScreenerPage, ScreenerRow, ScreenFilter
from fastapi.testclient import TestClient

from equicast_api.routers.v1.market.common import get_screener_store
from equicast_api.routers.v1.market.screener import query as module

BASE = "/api/v1/users/1/market"


class FakeStore:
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
    client.app.dependency_overrides[get_screener_store] = lambda: fake  # type: ignore[attr-defined]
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


def test_a_row_carries_every_figure_and_an_icon_link() -> None:
    response = module._row_response(
        row(cagr=12.4, website="https://www.apple.com", trend=(1.0, 2.0, 3.0)), None
    )
    assert response.model_dump() == {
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
        "icon_url": "/api/v1/market/icon?website=https%3A%2F%2Fwww.apple.com",
        "cagr": 12.4,
        "avg_volume": None,
        "volatility": None,
        "expiry": None,
        "in_scope": True,
        "trend": [1.0, 2.0, 3.0],
    }


def test_a_row_without_a_website_has_no_icon_link_and_no_trend() -> None:
    response = module._row_response(row(), None)
    assert response.icon_url is None
    assert response.trend == []
    assert response.cagr is None


def test_a_row_is_in_scope_when_its_symbol_is_in_the_set_or_there_is_none() -> None:
    assert module._row_response(row(), {"AAPL"}).in_scope is True
    assert module._row_response(row(), {"MSFT"}).in_scope is False
    assert module._row_response(row(), None).in_scope is True


def test_the_website_itself_is_not_exposed() -> None:
    assert (
        "website" not in module._row_response(row(website="https://x.example"), None).model_dump()
    )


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
