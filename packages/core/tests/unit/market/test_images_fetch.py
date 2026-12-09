"""More images tests: fetch."""

from __future__ import annotations

import logging
import socket
from email.message import Message
from typing import Any
from urllib.request import Request

import pytest

from equicast.errors import MarketDataError
from equicast.market import images
from equicast.market._settings import _MAX_NEWS_IMAGE_BYTES, _TIMEOUT_SECONDS
from equicast.market.images import fetch_news_image

from .images_helpers import _addrinfo, _isolated  # noqa: F401

URL = "https://media.zenfs.com/a/thumb.png"


class FakeReply:
    def __init__(self, body: bytes, content_type: str = "image/png") -> None:
        self.body = body
        self.headers = Message()
        self.headers["Content-Type"] = content_type
        self.read_sizes: list[int] = []

    def __enter__(self) -> FakeReply:
        return self

    def __exit__(self, *exc: object) -> None:
        return None

    def read(self, size: int = -1) -> bytes:
        self.read_sizes.append(size)
        return self.body if size < 0 else self.body[:size]


class Opener:
    def __init__(self, reply: FakeReply | None = None, error: Exception | None = None) -> None:
        self.reply = reply
        self.error = error
        self.calls: list[tuple[Request, float | None]] = []

    def __call__(self, request: Request, timeout: float | None = None) -> FakeReply:
        self.calls.append((request, timeout))
        if self.error is not None:
            raise self.error
        assert self.reply is not None
        return self.reply


def _open(monkeypatch: pytest.MonkeyPatch, opener: Opener) -> Opener:
    monkeypatch.setattr("urllib.request.urlopen", opener)
    return opener


@pytest.mark.parametrize(
    "url",
    [
        "http://media.zenfs.com/a.png",
        "https://127.0.0.1/a.png",
        "https://localhost/a.png",
        "https://unknown.example.com/a.png",
        "not a url",
        "",
    ],
)
def test_disallowed_addresses_give_none_without_a_request(
    monkeypatch: pytest.MonkeyPatch, url: str
) -> None:
    opener = _open(monkeypatch, Opener(FakeReply(b"img")))
    assert fetch_news_image(url) is None
    assert opener.calls == []


def test_a_host_resolving_privately_gives_none_without_a_request(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setattr(socket, "getaddrinfo", lambda *a, **k: _addrinfo("10.0.0.5"))
    opener = _open(monkeypatch, Opener(FakeReply(b"img")))
    assert fetch_news_image(URL) is None
    assert opener.calls == []


def test_a_host_that_does_not_resolve_gives_none(monkeypatch: pytest.MonkeyPatch) -> None:
    def fail(*args: object, **kwargs: object) -> list[tuple[Any, ...]]:
        raise socket.gaierror("no such host")

    monkeypatch.setattr(socket, "getaddrinfo", fail)
    opener = _open(monkeypatch, Opener(FakeReply(b"img")))
    assert fetch_news_image(URL) is None
    assert opener.calls == []


def test_default_host_returns_body_and_type(monkeypatch: pytest.MonkeyPatch) -> None:
    _open(monkeypatch, Opener(FakeReply(b"png-bytes", "image/png")))
    assert fetch_news_image(URL) == (b"png-bytes", "image/png")


def test_second_default_host_is_allowed(monkeypatch: pytest.MonkeyPatch) -> None:
    _open(monkeypatch, Opener(FakeReply(b"jpg", "image/jpeg")))
    assert fetch_news_image("https://s.yimg.com/uu/api/res/x.jpg") == (b"jpg", "image/jpeg")


def test_host_match_ignores_case(monkeypatch: pytest.MonkeyPatch) -> None:
    _open(monkeypatch, Opener(FakeReply(b"png")))
    assert fetch_news_image("https://MEDIA.ZENFS.COM/a.png") == (b"png", "image/png")


def test_a_learned_host_is_allowed(monkeypatch: pytest.MonkeyPatch) -> None:
    from equicast.market._hosts import _remember_image_hosts

    _open(monkeypatch, Opener(FakeReply(b"png")))
    assert fetch_news_image("https://cdn.example.com/a.png") is None
    _remember_image_hosts(["https://cdn.example.com/other.png"])
    assert fetch_news_image("https://cdn.example.com/a.png") == (b"png", "image/png")


def test_the_content_type_parameters_are_dropped(monkeypatch: pytest.MonkeyPatch) -> None:
    _open(monkeypatch, Opener(FakeReply(b"svg", "image/svg+xml; charset=utf-8")))
    assert fetch_news_image(URL) == (b"svg", "image/svg+xml")


def test_the_request_uses_the_url_a_browser_agent_and_the_shared_timeout(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    opener = _open(monkeypatch, Opener(FakeReply(b"png")))
    fetch_news_image(URL)
    [(request, timeout)] = opener.calls
    assert isinstance(request, Request)
    assert request.full_url == URL
    assert request.get_header("User-agent") == "Mozilla/5.0"
    assert timeout == _TIMEOUT_SECONDS


def test_at_most_the_size_limit_is_read(monkeypatch: pytest.MonkeyPatch) -> None:
    reply = FakeReply(b"x" * (_MAX_NEWS_IMAGE_BYTES + 10))
    _open(monkeypatch, Opener(reply))
    result = fetch_news_image(URL)
    assert reply.read_sizes == [_MAX_NEWS_IMAGE_BYTES]
    assert result is not None
    assert len(result[0]) == _MAX_NEWS_IMAGE_BYTES


def test_the_size_limit_is_a_few_megabytes() -> None:
    assert 0 < _MAX_NEWS_IMAGE_BYTES <= 10_000_000


def test_an_empty_body_gives_none(monkeypatch: pytest.MonkeyPatch) -> None:
    _open(monkeypatch, Opener(FakeReply(b"")))
    assert fetch_news_image(URL) is None


@pytest.mark.parametrize("kind", ["text/html", "application/json", "application/octet-stream"])
def test_a_non_image_type_gives_none(monkeypatch: pytest.MonkeyPatch, kind: str) -> None:
    _open(monkeypatch, Opener(FakeReply(b"<html>", kind)))
    assert fetch_news_image(URL) is None


def test_a_missing_content_type_gives_none(monkeypatch: pytest.MonkeyPatch) -> None:
    reply = FakeReply(b"data")
    del reply.headers["Content-Type"]
    _open(monkeypatch, Opener(reply))
    assert fetch_news_image(URL) is None


@pytest.mark.parametrize("error", [OSError("boom"), ConnectionError("reset"), TimeoutError("slow")])
def test_network_errors_become_market_data_errors(
    monkeypatch: pytest.MonkeyPatch, error: OSError
) -> None:
    _open(monkeypatch, Opener(error=error))
    with pytest.raises(MarketDataError, match="could not fetch the news image") as caught:
        fetch_news_image(URL)
    assert caught.value.__cause__ is error


def test_a_failure_is_logged_with_the_host_only(
    monkeypatch: pytest.MonkeyPatch, caplog: pytest.LogCaptureFixture
) -> None:
    _open(monkeypatch, Opener(error=OSError("boom")))
    with caplog.at_level(logging.WARNING), pytest.raises(MarketDataError):
        fetch_news_image("https://media.zenfs.com/secret/path.png?token=abc")
    messages = " ".join(record.getMessage() for record in caplog.records)
    assert "media.zenfs.com" in messages
    assert "token=abc" not in messages


def test_other_errors_are_not_swallowed(monkeypatch: pytest.MonkeyPatch) -> None:
    _open(monkeypatch, Opener(error=RuntimeError("bug")))
    with pytest.raises(RuntimeError):
        fetch_news_image(URL)


def test_module_exposes_the_documented_names() -> None:
    assert callable(images.fetch_news_image)
