import logging
import socket
from email.message import Message
from pathlib import Path
from typing import Any
from urllib.request import Request

import pytest

from equicast_market import MarketDataError, images
from equicast_market.config import MAX_NEWS_IMAGE_BYTES, TIMEOUT_SECONDS
from equicast_market.images import _resolves_publicly, fetch_news_image

URL = "https://media.zenfs.com/a/thumb.png"
PUBLIC = "93.184.216.34"


def _addrinfo(*addresses: str) -> list[tuple[Any, ...]]:
    return [(socket.AF_INET, socket.SOCK_STREAM, 6, "", (a, 443)) for a in addresses]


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


@pytest.fixture(autouse=True)
def _isolated(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    """Use a temporary hosts file and resolve every host to a public address by default."""
    monkeypatch.setenv("LOCALAPPDATA", str(tmp_path))
    monkeypatch.setattr(socket, "getaddrinfo", lambda *a, **k: _addrinfo(PUBLIC))


def _open(monkeypatch: pytest.MonkeyPatch, opener: Opener) -> Opener:
    monkeypatch.setattr("urllib.request.urlopen", opener)
    return opener


# --- _resolves_publicly -------------------------------------------------------------------------


def test_public_address_resolves_publicly() -> None:
    assert _resolves_publicly("media.zenfs.com") is True


@pytest.mark.parametrize(
    "address",
    ["127.0.0.1", "10.0.0.5", "192.168.1.10", "172.16.0.1", "169.254.169.254", "0.0.0.0"],  # noqa: S104
)
def test_private_address_does_not_resolve_publicly(
    monkeypatch: pytest.MonkeyPatch, address: str
) -> None:
    monkeypatch.setattr(socket, "getaddrinfo", lambda *a, **k: _addrinfo(address))
    assert _resolves_publicly("host.example.com") is False


def test_every_resolved_address_must_be_public(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(socket, "getaddrinfo", lambda *a, **k: _addrinfo(PUBLIC, "10.0.0.5"))
    assert _resolves_publicly("host.example.com") is False


def test_several_public_addresses_are_fine(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(socket, "getaddrinfo", lambda *a, **k: _addrinfo(PUBLIC, "8.8.8.8"))
    assert _resolves_publicly("host.example.com") is True


def test_ipv6_loopback_is_not_public(monkeypatch: pytest.MonkeyPatch) -> None:
    found = [(socket.AF_INET6, socket.SOCK_STREAM, 6, "", ("::1", 443, 0, 0))]
    monkeypatch.setattr(socket, "getaddrinfo", lambda *a, **k: found)
    assert _resolves_publicly("host.example.com") is False


def test_no_addresses_is_not_public(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(socket, "getaddrinfo", lambda *a, **k: [])
    assert _resolves_publicly("host.example.com") is False


def test_a_failed_lookup_is_not_public(monkeypatch: pytest.MonkeyPatch) -> None:
    def fail(*args: object, **kwargs: object) -> list[tuple[Any, ...]]:
        raise socket.gaierror("no such host")

    monkeypatch.setattr(socket, "getaddrinfo", fail)
    assert _resolves_publicly("nope.example.com") is False


def test_lookup_asks_for_the_https_port(monkeypatch: pytest.MonkeyPatch) -> None:
    seen: list[tuple[Any, ...]] = []

    def record(*args: Any, **kwargs: Any) -> list[tuple[Any, ...]]:
        seen.append((args, kwargs))
        return _addrinfo(PUBLIC)

    monkeypatch.setattr(socket, "getaddrinfo", record)
    _resolves_publicly("media.zenfs.com")
    assert seen[0][0] == ("media.zenfs.com", 443)
    assert seen[0][1] == {"type": socket.SOCK_STREAM}


# --- fetch_news_image: refusals, no request made --------------------------------------------------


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


# --- fetch_news_image: successful fetches ---------------------------------------------------------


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
    from equicast_market.hosts import remember_image_hosts

    _open(monkeypatch, Opener(FakeReply(b"png")))
    assert fetch_news_image("https://cdn.example.com/a.png") is None
    remember_image_hosts(["https://cdn.example.com/other.png"])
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
    assert timeout == TIMEOUT_SECONDS


def test_at_most_the_size_limit_is_read(monkeypatch: pytest.MonkeyPatch) -> None:
    reply = FakeReply(b"x" * (MAX_NEWS_IMAGE_BYTES + 10))
    _open(monkeypatch, Opener(reply))
    result = fetch_news_image(URL)
    assert reply.read_sizes == [MAX_NEWS_IMAGE_BYTES]
    assert result is not None
    assert len(result[0]) == MAX_NEWS_IMAGE_BYTES


def test_the_size_limit_is_a_few_megabytes() -> None:
    assert 0 < MAX_NEWS_IMAGE_BYTES <= 10_000_000


# --- fetch_news_image: unusable replies ---------------------------------------------------------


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


# --- fetch_news_image: errors -------------------------------------------------------------------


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
