from typing import Any

import pytest
from equicast_screener import ScreenerInputError
from equicast_screener.models import ScreenerPage, ScreenerRow, ScreenFilter, SyncStatus
from fastapi.testclient import TestClient

from equicast_api.routers.v1.market import screener as module
from equicast_api.routers.v1.market.common import get_screener_store, get_screener_sync

BASE = "/api/v1/market"


class FakeStore:
    def __init__(self) -> None:
        self.page = ScreenerPage((), 0)
        self.filters: list[ScreenFilter] = []
        self.lists: dict[str, Any] = {}
        self.calls: list[tuple[str, tuple[Any, ...]]] = []
        self.error: Exception | None = None

    def query(self, screen: ScreenFilter) -> ScreenerPage:
        self.filters.append(screen)
        if self.error:
            raise self.error
        return self.page

    def exchanges(self, instrument_type: str, region: str | None) -> list[tuple[str, int]]:
        self.calls.append(("exchanges", (instrument_type, region)))
        return self.lists.get("exchanges", [])  # type: ignore[no-any-return]

    def sectors(self, instrument_type: str) -> list[tuple[str, int]]:
        self.calls.append(("sectors", (instrument_type,)))
        return self.lists.get("sectors", [])  # type: ignore[no-any-return]

    def industries(self, instrument_type: str, sector: str | None) -> list[tuple[str, int]]:
        self.calls.append(("industries", (instrument_type, sector)))
        return self.lists.get("industries", [])  # type: ignore[no-any-return]


class FakeSync:
    def __init__(self) -> None:
        self.current = SyncStatus("idle", 0, 0, None, "daily", 0)
        self.started: list[bool] = []
        self.can_start = True
        self.modes: list[str] = []
        self.threads: list[int] = []
        self.thread_error: Exception | None = None

    def status(self) -> SyncStatus:
        return self.current

    def start(self, force: bool = False) -> bool:
        self.started.append(force)
        return self.can_start

    def set_refresh_mode(self, mode: str) -> None:
        self.modes.append(mode)

    def set_threads(self, count: int) -> None:
        if self.thread_error:
            raise self.thread_error
        self.threads.append(count)


@pytest.fixture
def store(client: TestClient) -> FakeStore:
    fake = FakeStore()
    client.app.dependency_overrides[get_screener_store] = lambda: fake  # type: ignore[attr-defined]
    return fake


@pytest.fixture
def sync(client: TestClient) -> FakeSync:
    fake = FakeSync()
    client.app.dependency_overrides[get_screener_sync] = lambda: fake  # type: ignore[attr-defined]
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


# --- a row --------------------------------------------------------------------------------------


def test_a_row_carries_every_figure_and_an_icon_link() -> None:
    response = module._row_response(
        row(cagr=12.4, website="https://www.apple.com", trend=(1.0, 2.0, 3.0))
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
        "trend": [1.0, 2.0, 3.0],
    }


def test_a_row_without_a_website_has_no_icon_link_and_no_trend() -> None:
    response = module._row_response(row())
    assert response.icon_url is None
    assert response.trend == []
    assert response.cagr is None


def test_the_website_itself_is_not_exposed() -> None:
    assert "website" not in module._row_response(row(website="https://x.example")).model_dump()


# --- screening ----------------------------------------------------------------------------------


def test_a_screen_returns_the_page(client: TestClient, store: FakeStore) -> None:
    store.page = ScreenerPage((row(), row(symbol="MSFT")), 1284)
    body = client.get(f"{BASE}/screener").json()
    assert body["total"] == 1284
    assert [r["symbol"] for r in body["rows"]] == ["AAPL", "MSFT"]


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


# --- exchanges, sectors, industries -------------------------------------------------------------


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


# --- status -------------------------------------------------------------------------------------


def test_the_status_of_an_idle_screener(client: TestClient, sync: FakeSync) -> None:
    assert client.get(f"{BASE}/screener/status").json() == {
        "state": "idle",
        "done": 0,
        "total": 0,
        "ready": 0,
        "last_completed": None,
        "refresh_mode": "daily",
        "error": "",
        "rate_limited": False,
        "resume_in": 0,
        "phase": "prices",
        "threads": 0,
        "max_threads": 1,
    }


def test_the_status_of_a_running_refresh(client: TestClient, sync: FakeSync) -> None:
    sync.current = SyncStatus(
        "running",
        400,
        29000,
        1_772_000_000.0,
        "weekly",
        28500,
        phase="profiles",
        threads=4,
        max_threads=8,
    )
    body = client.get(f"{BASE}/screener/status").json()
    assert (body["state"], body["done"], body["total"], body["ready"]) == (
        "running",
        400,
        29000,
        28500,
    )
    assert (body["refresh_mode"], body["phase"], body["threads"], body["max_threads"]) == (
        "weekly",
        "profiles",
        4,
        8,
    )
    assert body["last_completed"].startswith("2026-02-")
    assert body["last_completed"].endswith(("Z", "+00:00"))


def test_a_failed_refresh_reports_why_cut_to_two_hundred_characters(
    client: TestClient, sync: FakeSync
) -> None:
    sync.current = SyncStatus(
        "failed",
        1,
        2,
        None,
        "daily",
        0,
        error="e" * 500,
        rate_limited=True,
        resume_in=30,
        phase="waiting",
    )
    body = client.get(f"{BASE}/screener/status").json()
    assert body["state"] == "failed"
    assert body["error"] == "e" * 200
    assert (body["rate_limited"], body["resume_in"], body["phase"]) == (True, 30, "waiting")


def test_a_zero_completion_time_means_never(client: TestClient, sync: FakeSync) -> None:
    sync.current = SyncStatus("idle", 0, 0, 0.0, "daily", 0)
    assert client.get(f"{BASE}/screener/status").json()["last_completed"] is None


# --- refreshing ---------------------------------------------------------------------------------


def test_a_refresh_is_started_by_force(client: TestClient, sync: FakeSync) -> None:
    response = client.post(f"{BASE}/screener/refresh")
    assert response.status_code == 202
    assert response.content == b""
    assert sync.started == [True]


def test_a_refresh_while_one_runs_is_409(client: TestClient, sync: FakeSync) -> None:
    sync.can_start = False
    response = client.post(f"{BASE}/screener/refresh")
    assert response.status_code == 409
    assert response.json()["detail"] == "a refresh is already running"


@pytest.mark.parametrize("mode", ["daily", "weekly", "manual"])
def test_the_refresh_mode_is_passed_on(client: TestClient, sync: FakeSync, mode: str) -> None:
    assert client.put(f"{BASE}/screener/refresh-mode", json={"mode": mode}).status_code == 204
    assert sync.modes == [mode]


@pytest.mark.parametrize("body", [{"mode": "hourly"}, {"mode": ""}, {}])
def test_an_unknown_refresh_mode_is_422(
    client: TestClient, sync: FakeSync, body: dict[str, str]
) -> None:
    assert client.put(f"{BASE}/screener/refresh-mode", json=body).status_code == 422
    assert sync.modes == []


@pytest.mark.parametrize("count", [0, 1, 8, 1024])
def test_the_thread_count_is_passed_on(client: TestClient, sync: FakeSync, count: int) -> None:
    assert client.put(f"{BASE}/screener/threads", json={"threads": count}).status_code == 204
    assert sync.threads == [count]


@pytest.mark.parametrize("count", [-1, 1025, "many"])
def test_a_thread_count_out_of_range_is_422(client: TestClient, sync: FakeSync, count: Any) -> None:
    assert client.put(f"{BASE}/screener/threads", json={"threads": count}).status_code == 422
    assert sync.threads == []


def test_more_threads_than_the_computer_allows_is_422(client: TestClient, sync: FakeSync) -> None:
    sync.thread_error = ScreenerInputError("threads must be between 0 and 8")
    response = client.put(f"{BASE}/screener/threads", json={"threads": 100})
    assert response.status_code == 422
    assert response.json()["detail"] == "threads must be between 0 and 8"


# --- the ticker request -------------------------------------------------------------------------


def test_the_ticker_request_without_a_type(client: TestClient) -> None:
    from urllib.parse import parse_qs, urlsplit

    url = client.get(f"{BASE}/ticker-request", params={"q": "newco"}).json()["url"]
    query = parse_qs(urlsplit(url).query)
    assert query["title"] == ["[Ticker] NEWCO: missing ticker"]
    assert "| Type | - |" in query["body"][0]


@pytest.mark.parametrize(
    "params", [{"q": ""}, {"q": "  "}, {}, {"q": "x" * 51}, {"q": "x", "type": "BOND"}]
)
def test_an_invalid_ticker_request_is_422(client: TestClient, params: dict[str, str]) -> None:
    assert client.get(f"{BASE}/ticker-request", params=params).status_code == 422


def test_only_get_is_allowed_on_the_listing_routes(client: TestClient) -> None:
    assert client.post(f"{BASE}/screener").status_code == 405
    assert client.get(f"{BASE}/screener/refresh").status_code == 405
