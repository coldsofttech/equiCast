"""News images and company icons: what the provider learns, and what may then be fetched."""

from __future__ import annotations

import socket
from email.message import Message
from typing import Any
from urllib.request import Request

import pytest

from equicast.errors import MarketDataError
from equicast.market._hosts import _allowed_hosts, _hosts_path
from equicast.market.images import fetch_news_image

from .world import World

PNG = b"\x89PNG\r\n\x1a\n-pixels"


class Reply:
    def __init__(self, body: bytes, kind: str) -> None:
        self.body = body
        self.headers = Message()
        self.headers["Content-Type"] = kind

    def __enter__(self) -> Reply:
        return self

    def __exit__(self, *exc: object) -> None:
        return None

    def read(self, size: int = -1) -> bytes:
        return self.body if size < 0 else self.body[:size]


@pytest.fixture
def network(monkeypatch: pytest.MonkeyPatch) -> list[str]:
    """Serve images and icons from memory, resolve every host publicly, and log the URLs."""
    asked: list[str] = []

    def urlopen(target: Any, timeout: float | None = None) -> Reply:
        url = target.full_url if isinstance(target, Request) else str(target)
        asked.append(url)
        if "unreachable" in url:
            raise OSError("connection refused")
        if "favicons" in url:
            return Reply(b"ICON", "image/x-icon")
        return Reply(PNG, "image/png")

    monkeypatch.setattr("urllib.request.urlopen", urlopen)
    monkeypatch.setattr(
        socket,
        "getaddrinfo",
        lambda *a, **k: [(socket.AF_INET, socket.SOCK_STREAM, 6, "", ("93.184.216.34", 443))],
    )
    return asked


IMAGE = "https://img.newsfeed.example/chip.jpg"


def test_an_unseen_host_is_refused_until_the_news_is_read(
    market: Any, world: World, network: list[str]
) -> None:
    assert fetch_news_image(IMAGE) is None
    assert network == []
    market.news("AAPL")
    assert fetch_news_image(IMAGE) == (PNG, "image/png")
    assert network == [IMAGE]


def test_the_learned_host_is_stored_for_later_runs(market: Any, world: World) -> None:
    assert "img.newsfeed.example" not in _allowed_hosts()
    market.news("AAPL")
    assert "img.newsfeed.example" in _allowed_hosts()
    assert _hosts_path().is_file()


def test_the_default_yahoo_hosts_work_before_any_news(network: list[str]) -> None:
    assert fetch_news_image("https://s.yimg.com/uu/api/res/a.jpg") == (PNG, "image/png")


def test_other_hosts_stay_refused(market: Any, world: World, network: list[str]) -> None:
    market.news("AAPL")
    assert fetch_news_image("https://evil.example/a.jpg") is None
    assert fetch_news_image("http://img.newsfeed.example/chip.jpg") is None
    assert fetch_news_image("https://127.0.0.1/a.jpg") is None
    assert network == []


def test_a_learned_host_that_resolves_privately_is_refused(
    market: Any, world: World, network: list[str], monkeypatch: pytest.MonkeyPatch
) -> None:
    market.news("AAPL")
    monkeypatch.setattr(
        socket,
        "getaddrinfo",
        lambda *a, **k: [(socket.AF_INET, socket.SOCK_STREAM, 6, "", ("10.0.0.7", 443))],
    )
    assert fetch_news_image(IMAGE) is None
    assert network == []


def test_a_news_image_that_cannot_be_fetched_is_reported(
    market: Any, world: World, network: list[str]
) -> None:
    world.tickers["AAPL"]["news"][0]["content"]["thumbnail"] = {
        "originalUrl": "https://unreachable.example/a.jpg"
    }
    market.news("AAPL")
    with pytest.raises(MarketDataError, match="could not fetch the news image"):
        fetch_news_image("https://unreachable.example/a.jpg")


def test_news_without_https_images_teaches_nothing(market: Any, world: World) -> None:
    world.tickers["AAPL"]["news"][0]["content"]["thumbnail"] = {
        "originalUrl": "http://plain.example/a.jpg"
    }
    market.news("AAPL")
    assert "plain.example" not in _allowed_hosts()


# --- icons --------------------------------------------------------------------------------------


def test_icon_for_a_website(market: Any, network: list[str]) -> None:
    assert market.icon("https://www.apple.com/about") == b"ICON"
    assert network == ["https://www.google.com/s2/favicons?domain=www.apple.com&sz=64"]


def test_icons_are_cached(market: Any, network: list[str]) -> None:
    market.icon("https://www.apple.com")
    market.icon("  HTTPS://WWW.APPLE.COM ")
    assert len(network) == 1


def test_an_invalid_website_has_no_icon_and_no_request(market: Any, network: list[str]) -> None:
    assert market.icon("localhost") is None
    assert market.icon("https://127.0.0.1") is None
    assert network == []


def test_an_unreachable_icon_service_is_reported(
    market: Any, monkeypatch: pytest.MonkeyPatch
) -> None:
    def boom(url: str, timeout: float | None = None) -> Any:
        raise OSError("no route")

    monkeypatch.setattr("urllib.request.urlopen", boom)
    with pytest.raises(MarketDataError, match="could not fetch the company icon"):
        market.icon("https://www.apple.com")


def test_the_icon_of_a_found_website_round_trip(
    market: Any, world: World, network: list[str]
) -> None:
    [apple] = [i for i in market.search("apple") if i.symbol == "AAPL"]
    assert market.icon(apple.website) == b"ICON"
