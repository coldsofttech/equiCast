from collections.abc import Iterator
from pathlib import Path

import pytest
from equicast import MarketSearch
from equicast_market.providers import Provider
from equicast_screener import ScreenerStore, ScreenerSync
from fastapi import Depends, FastAPI
from fastapi.testclient import TestClient

from equicast_api.live import LiveQuotes
from equicast_api.routers.v1.market import common
from equicast_api.routers.v1.market.common import (
    ICON_ERRORS,
    SEARCH_ERRORS,
    Market,
    get_live_quotes,
    get_market_search,
    get_screener_store,
    get_screener_sync,
    icon_url,
)


@pytest.fixture(autouse=True)
def _fresh_caches() -> Iterator[None]:
    caches = (get_screener_store, get_screener_sync, common._market_search, get_live_quotes)
    for cache in caches:
        cache.cache_clear()
    yield
    for cache in caches:
        cache.cache_clear()


# --- documentation of errors --------------------------------------------------------------------


def test_the_documented_error_statuses() -> None:
    assert set(ICON_ERRORS) == {404, 422, 502}
    assert set(SEARCH_ERRORS) == {422, 502}
    assert all("description" in entry for entry in (*ICON_ERRORS.values(), *SEARCH_ERRORS.values()))


# --- icon_url -----------------------------------------------------------------------------------


@pytest.mark.parametrize(
    ("website", "expected"),
    [
        (
            "https://www.apple.com",
            "/api/v1/market/icon?website=https%3A%2F%2Fwww.apple.com",
        ),
        ("apple.com", "/api/v1/market/icon?website=apple.com"),
        (
            "https://www.apple.com/a path?x=1&y=2",
            "/api/v1/market/icon?website=https%3A%2F%2Fwww.apple.com%2Fa%20path%3Fx%3D1%26y%3D2",
        ),
    ],
)
def test_a_valid_website_gives_a_link_with_the_address_encoded(website: str, expected: str) -> None:
    assert icon_url(website) == expected


@pytest.mark.parametrize(
    "website", ["", "   ", "localhost", "https://127.0.0.1", "not a site", "https://exa mple.com"]
)
def test_an_unusable_website_gives_no_link(website: str) -> None:
    assert icon_url(website) is None


# --- the Screener's data ------------------------------------------------------------------------


def test_the_screener_store_lives_next_to_the_apps_database(tmp_path: Path) -> None:
    store = get_screener_store()
    assert isinstance(store, ScreenerStore)
    expected = tmp_path / "ColdSoft Technologies" / "equiCast" / "cache" / "screener" / "cache.db"
    assert store._path == expected


def test_the_screener_store_is_built_once() -> None:
    assert get_screener_store() is get_screener_store()


def test_the_screener_job_is_built_once_on_that_store() -> None:
    sync = get_screener_sync()
    assert isinstance(sync, ScreenerSync)
    assert get_screener_sync() is sync


# --- the market search --------------------------------------------------------------------------


def test_a_market_search_is_built_per_provider_and_kept() -> None:
    first = common._market_search(Provider.YAHOO_FINANCE)
    assert isinstance(first, MarketSearch)
    assert common._market_search(Provider.YAHOO_FINANCE) is first


def test_the_cache_lives_next_to_the_apps_database(tmp_path: Path) -> None:
    search = common._market_search(Provider.YAHOO_FINANCE)
    cached = search._provider
    assert cached._cache.directory == str(  # type: ignore[attr-defined]
        tmp_path / "ColdSoft Technologies" / "equiCast" / "cache" / "market"
    )


def test_the_dependency_defaults_to_yahoo_finance() -> None:
    assert get_market_search() is common._market_search(Provider.YAHOO_FINANCE)


def test_the_dependency_reads_the_provider_header() -> None:
    app = FastAPI()

    @app.get("/who")
    def who(market: Market) -> dict[str, bool]:
        return {"same": market is common._market_search(Provider.YAHOO_FINANCE)}

    client = TestClient(app)
    assert client.get("/who").json() == {"same": True}
    assert client.get("/who", headers={"X-Market-Provider": "yahoo_finance"}).json() == {
        "same": True
    }
    assert client.get("/who", headers={"X-Market-Provider": "bloomberg"}).status_code == 422


def test_the_provider_header_is_documented() -> None:
    app = FastAPI()

    @app.get("/who")
    def who(market: Market) -> None: ...

    parameter = app.openapi()["paths"]["/who"]["get"]["parameters"][0]
    assert parameter["name"] == "x-market-provider"
    assert parameter["in"] == "header"
    assert parameter["schema"]["default"] == "yahoo_finance"


def test_the_dependency_aliases_use_the_functions() -> None:
    def fake() -> str:
        return "fake"

    app = FastAPI()

    @app.get("/x")
    def route(market: Market) -> str:
        return str(market)

    app.dependency_overrides[get_market_search] = fake
    assert TestClient(app).get("/x").json() == "fake"
    assert Depends is not None


# --- live prices --------------------------------------------------------------------------------


def test_the_live_refresher_is_built_once(monkeypatch: pytest.MonkeyPatch) -> None:
    live = get_live_quotes()
    assert isinstance(live, LiveQuotes)
    assert get_live_quotes() is live


def test_the_live_refresher_asks_the_search_of_the_named_provider(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    seen: list[str] = []

    def quote(self: MarketSearch, symbol: str) -> str:
        seen.append(symbol)
        return "q"

    monkeypatch.setattr(MarketSearch, "quote", quote)
    live = get_live_quotes()
    assert live._fetch("yahoo_finance", "aapl") == "q"  # type: ignore[comparison-overlap]
    assert seen == ["aapl"]
    live.stop()


def test_the_live_refresher_refuses_an_unknown_provider() -> None:
    live = get_live_quotes()
    with pytest.raises(ValueError, match="is not a valid Provider"):
        live._fetch("bloomberg", "aapl")
