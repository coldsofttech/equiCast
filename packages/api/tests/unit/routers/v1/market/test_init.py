from typing import Any

import pytest
from equicast.errors import MarketDataError
from equicast.market import Instrument
from fastapi.testclient import TestClient

from equicast_api._routers._v1 import _market as module

BASE = "/api/v1/users/me/market"
PUBLIC = "/api/v1/market"
APPLE = Instrument("AAPL", "Apple Inc.", "NMS", "Equity", "https://www.apple.com")


# --- search -------------------------------------------------------------------------------------


def test_search_returns_the_matches_with_icon_links(client: TestClient, market: Any) -> None:
    market.results["search"] = [APPLE, Instrument("VWRL.L", "Vanguard", "LSE", "ETF")]
    body = client.get(f"{BASE}/search", params={"q": "a"}).json()
    assert body[0] == {
        "symbol": "AAPL",
        "name": "Apple Inc.",
        "exchange": "NMS",
        "instrument_type": "Equity",
        "website": "https://www.apple.com",
        "icon_url": "/api/v1/market/icon?website=https%3A%2F%2Fwww.apple.com",
    }
    assert body[1]["icon_url"] is None


def test_search_with_no_matches_is_an_empty_list(client: TestClient) -> None:
    assert client.get(f"{BASE}/search", params={"q": "nothing"}).json() == []


def test_search_passes_the_query_to_the_vendor(client: TestClient, market: Any) -> None:
    client.get(f"{BASE}/search", params={"q": "apple"})
    assert market.called("search") == [("apple", 10)]


def test_a_vendor_failure_is_502(client: TestClient, market: Any) -> None:
    market.results["search"] = MarketDataError("offline")
    response = client.get(f"{BASE}/search", params={"q": "apple"})
    assert response.status_code == 502
    assert response.json()["detail"] == "offline"


def test_a_query_the_search_refuses_is_422(client: TestClient, market: Any) -> None:
    market.results["search"] = ValueError("query must not be empty")
    assert client.get(f"{BASE}/search", params={"q": " "}).status_code == 422


@pytest.mark.parametrize("params", [{}, {"q": "x" * 51}])
def test_a_missing_or_too_long_query_is_422(client: TestClient, params: dict[str, str]) -> None:
    assert client.get(f"{BASE}/search", params=params).status_code == 422


# --- the icon -----------------------------------------------------------------------------------


def test_an_icon_is_returned_as_a_cacheable_png(client: TestClient, market: Any) -> None:
    market.results["icon"] = b"\x89PNG"
    response = client.get(f"{PUBLIC}/icon", params={"website": "https://www.apple.com"})
    assert response.status_code == 200
    assert response.content == b"\x89PNG"
    assert response.headers["content-type"] == "image/png"
    assert response.headers["cache-control"] == "max-age=2592000"
    assert response.headers["etag"].startswith('"')
    assert market.called("icon") == [("https://www.apple.com",)]


def test_an_icon_the_caller_already_has_is_304(client: TestClient, market: Any) -> None:
    market.results["icon"] = b"\x89PNG"
    params = {"website": "https://www.apple.com"}
    tag = client.get(f"{PUBLIC}/icon", params=params).headers["etag"]
    response = client.get(f"{PUBLIC}/icon", params=params, headers={"If-None-Match": tag})
    assert (response.status_code, response.content) == (304, b"")


def test_a_website_without_an_icon_is_404(client: TestClient) -> None:
    assert client.get(f"{PUBLIC}/icon", params={"website": "https://x.example"}).status_code == 404


def test_an_icon_service_failure_is_502(client: TestClient, market: Any) -> None:
    market.results["icon"] = MarketDataError("down")
    assert client.get(f"{PUBLIC}/icon", params={"website": "https://x.example"}).status_code == 502


def test_an_invalid_website_is_422(client: TestClient, market: Any) -> None:
    market.results["icon"] = ValueError("bad website")
    assert client.get(f"{PUBLIC}/icon", params={"website": "x"}).status_code == 422


@pytest.mark.parametrize("params", [{}, {"website": "w" * 254}])
def test_a_missing_or_too_long_website_is_422(client: TestClient, params: dict[str, str]) -> None:
    assert client.get(f"{PUBLIC}/icon", params=params).status_code == 422


# --- the news thumbnail -------------------------------------------------------------------------


def test_a_news_image_is_returned_with_its_type(
    client: TestClient, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr(module, "fetch_news_image", lambda url: (b"jpegdata", "image/jpeg"))
    response = client.get(f"{PUBLIC}/news-image", params={"url": "https://s.yimg.com/a.jpg"})
    assert response.status_code == 200
    assert response.content == b"jpegdata"
    assert response.headers["content-type"] == "image/jpeg"
    assert response.headers["cache-control"] == "max-age=86400"


def test_the_address_is_passed_on_unchanged(
    client: TestClient, monkeypatch: pytest.MonkeyPatch
) -> None:
    seen: list[str] = []
    monkeypatch.setattr(module, "fetch_news_image", lambda url: seen.append(url))
    client.get(f"{PUBLIC}/news-image", params={"url": "https://s.yimg.com/a.jpg?x=1"})
    assert seen == ["https://s.yimg.com/a.jpg?x=1"]


def test_a_refused_address_is_404(client: TestClient, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(module, "fetch_news_image", lambda url: None)
    response = client.get(f"{PUBLIC}/news-image", params={"url": "https://evil.example/a.jpg"})
    assert response.status_code == 404
    assert response.json()["detail"] == "no image at this address"


def test_a_fetch_failure_is_502(client: TestClient, monkeypatch: pytest.MonkeyPatch) -> None:
    def fail(url: str) -> None:
        raise MarketDataError("could not fetch the news image")

    monkeypatch.setattr(module, "fetch_news_image", fail)
    assert (
        client.get(f"{PUBLIC}/news-image", params={"url": "https://s.yimg.com/a.jpg"}).status_code
        == 502
    )


@pytest.mark.parametrize("params", [{}, {"url": "u" * 2001}])
def test_a_missing_or_too_long_address_is_422(client: TestClient, params: dict[str, str]) -> None:
    assert client.get(f"{PUBLIC}/news-image", params=params).status_code == 422


# --- the cache ----------------------------------------------------------------------------------


def test_the_cache_can_be_reset(client: TestClient, market: Any) -> None:
    response = client.delete(f"{BASE}/cache")
    assert response.status_code == 204
    assert response.content == b""
    assert market.called("clear_cache") == [()]


def test_only_delete_resets_the_cache(client: TestClient) -> None:
    assert client.get(f"{BASE}/cache").status_code == 405


def test_the_router_has_the_market_prefix_and_tag() -> None:
    assert module.router.prefix == "/market"
    assert module.router.tags == ["market"]


def test_a_stored_news_image_is_returned_without_asking_the_site(
    client: TestClient, monkeypatch: pytest.MonkeyPatch
) -> None:
    from equicast_api import _market_sync

    monkeypatch.setattr(_market_sync, "stored_news_image", lambda url: (b"kept", "image/png"))
    monkeypatch.setattr(module, "fetch_news_image", lambda url: pytest.fail("asked the site"))
    response = client.get(f"{PUBLIC}/news-image", params={"url": "https://s.yimg.com/a.jpg"})
    assert (response.content, response.headers["content-type"]) == (b"kept", "image/png")


def test_a_fetched_news_image_is_kept_for_next_time(
    client: TestClient, monkeypatch: pytest.MonkeyPatch
) -> None:
    from equicast_api import _market_sync

    kept: list[tuple[str, bytes, str]] = []
    monkeypatch.setattr(module, "fetch_news_image", lambda url: (b"jpegdata", "image/jpeg"))
    monkeypatch.setattr(_market_sync, "keep_news_image", lambda *args: kept.append(args))
    client.get(f"{PUBLIC}/news-image", params={"url": "https://s.yimg.com/a.jpg"})
    assert kept == [("https://s.yimg.com/a.jpg", b"jpegdata", "image/jpeg")]
