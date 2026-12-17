"""More icons tests: favicon."""

from __future__ import annotations

import logging
from email.message import Message
from typing import Any
from urllib.parse import parse_qs, urlparse

import pytest

from equicast.errors import MarketDataError
from equicast.market._icons import _fetch_favicon
from equicast.market._settings import _MAX_ICON_BYTES


class FakeReply:
    """A minimal ``urlopen`` reply that records how much was read."""

    def __init__(self, body: bytes) -> None:
        self.body = body
        self.read_sizes: list[int] = []
        self.headers = Message()

    def __enter__(self) -> FakeReply:
        return self

    def __exit__(self, *exc: object) -> None:
        return None

    def read(self, size: int = -1) -> bytes:
        self.read_sizes.append(size)
        return self.body if size < 0 else self.body[:size]


class Opener:
    """Replaces ``urlopen``: records calls, returns a reply or raises."""

    def __init__(self, reply: FakeReply | None = None, error: Exception | None = None) -> None:
        self.reply = reply
        self.error = error
        self.calls: list[tuple[str, float | None]] = []

    def __call__(self, url: str, timeout: float | None = None) -> FakeReply:
        self.calls.append((url, timeout))
        if self.error is not None:
            raise self.error
        assert self.reply is not None
        return self.reply


def _patch(monkeypatch: pytest.MonkeyPatch, opener: Opener) -> Opener:
    monkeypatch.setattr("urllib.request.urlopen", opener)
    return opener


def test_fetch_favicon_returns_the_image(monkeypatch: pytest.MonkeyPatch) -> None:
    _patch(monkeypatch, Opener(FakeReply(b"\x89PNG-bytes")))
    assert _fetch_favicon("https://www.apple.com") == b"\x89PNG-bytes"


def test_fetch_favicon_returns_bytes(monkeypatch: pytest.MonkeyPatch) -> None:
    _patch(monkeypatch, Opener(FakeReply(b"abc")))
    assert type(_fetch_favicon("apple.com")) is bytes


def test_fetch_favicon_asks_the_icon_service_for_the_domain(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    opener = _patch(monkeypatch, Opener(FakeReply(b"x")))
    _fetch_favicon("https://Www.Apple.com/products")
    [(url, _)] = opener.calls
    parts = urlparse(url)
    assert (parts.scheme, parts.netloc, parts.path) == ("https", "www.google.com", "/s2/favicons")
    assert parse_qs(parts.query) == {"domain": ["www.apple.com"], "sz": ["64"]}


def test_fetch_favicon_uses_the_shared_timeout(monkeypatch: pytest.MonkeyPatch) -> None:
    from equicast.market._settings import _TIMEOUT_SECONDS

    opener = _patch(monkeypatch, Opener(FakeReply(b"x")))
    _fetch_favicon("apple.com")
    assert opener.calls[0][1] == _TIMEOUT_SECONDS


def test_fetch_favicon_reads_at_most_the_limit(monkeypatch: pytest.MonkeyPatch) -> None:
    reply = FakeReply(b"x" * (_MAX_ICON_BYTES + 500))
    _patch(monkeypatch, Opener(reply))
    result = _fetch_favicon("apple.com")
    assert reply.read_sizes == [_MAX_ICON_BYTES]
    assert result is not None
    assert len(result) == _MAX_ICON_BYTES


def test_fetch_favicon_gives_none_for_an_empty_reply(monkeypatch: pytest.MonkeyPatch) -> None:
    _patch(monkeypatch, Opener(FakeReply(b"")))
    assert _fetch_favicon("apple.com") is None


@pytest.mark.parametrize("website", ["", "localhost", "https://127.0.0.1", "not a site"])
def test_fetch_favicon_gives_none_for_an_invalid_address_without_a_request(
    monkeypatch: pytest.MonkeyPatch, website: str
) -> None:
    opener = _patch(monkeypatch, Opener(FakeReply(b"x")))
    assert _fetch_favicon(website) is None
    assert opener.calls == []


@pytest.mark.parametrize("error", [OSError("boom"), ConnectionError("reset"), TimeoutError("slow")])
def test_fetch_favicon_wraps_network_errors(
    monkeypatch: pytest.MonkeyPatch, error: OSError
) -> None:
    _patch(monkeypatch, Opener(error=error))
    with pytest.raises(MarketDataError, match="could not fetch the company icon") as caught:
        _fetch_favicon("apple.com")
    assert caught.value.__cause__ is error


def test_fetch_favicon_logs_a_warning_on_failure(
    monkeypatch: pytest.MonkeyPatch, caplog: pytest.LogCaptureFixture
) -> None:
    _patch(monkeypatch, Opener(error=OSError("boom")))
    with caplog.at_level(logging.WARNING), pytest.raises(MarketDataError):
        _fetch_favicon("https://www.apple.com")
    assert any("www.apple.com" in record.getMessage() for record in caplog.records)


def test_fetch_favicon_does_not_catch_other_errors(monkeypatch: pytest.MonkeyPatch) -> None:
    _patch(monkeypatch, Opener(error=RuntimeError("bug")))
    with pytest.raises(RuntimeError):
        _fetch_favicon("apple.com")


def test_fetch_favicon_cannot_be_pointed_at_another_host(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    opener = _patch(monkeypatch, Opener(FakeReply(b"x")))
    tricky: list[Any] = ["https://evil.com@apple.com", "apple.com/?domain=evil.com"]
    for website in tricky:
        _fetch_favicon(website)
    for url, _ in opener.calls:
        assert urlparse(url).netloc == "www.google.com"
        assert parse_qs(urlparse(url).query)["domain"] == ["apple.com"]
