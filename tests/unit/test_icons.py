import logging
from typing import Any
from urllib.parse import parse_qs, urlparse

import pytest

from equicast_market import MarketDataError
from equicast_market.config import FAVICON_URL, MAX_ICON_BYTES
from equicast_market.icons import domain_of, fetch_favicon


class FakeReply:
    """A minimal ``urlopen`` reply that records how much was read."""

    def __init__(self, body: bytes) -> None:
        self.body = body
        self.read_sizes: list[int] = []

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


# --- constants ----------------------------------------------------------------------------------


def test_favicon_url_is_https_and_takes_a_domain() -> None:
    assert FAVICON_URL.startswith("https://")
    assert "{domain}" in FAVICON_URL


def test_max_icon_bytes_is_a_sensible_limit() -> None:
    assert 0 < MAX_ICON_BYTES <= 1_000_000


# --- domain_of ----------------------------------------------------------------------------------


@pytest.mark.parametrize(
    ("website", "domain"),
    [
        ("https://www.apple.com", "www.apple.com"),
        ("http://apple.com/path?q=1#x", "apple.com"),
        ("apple.com", "apple.com"),
        ("www.apple.com/path", "www.apple.com"),
        ("//apple.com", "apple.com"),
        ("HTTPS://WWW.Apple.COM", "www.apple.com"),
        ("https://apple.com:8443/a", "apple.com"),
        ("https://user:pw@apple.com", "apple.com"),
        ("https://sub.domain.example.co.uk", "sub.domain.example.co.uk"),
        ("https://my-site.example.com", "my-site.example.com"),
        ("https://a1.example.io", "a1.example.io"),
    ],
)
def test_domain_of_returns_the_lowercase_host(website: str, domain: str) -> None:
    assert domain_of(website) == domain


@pytest.mark.parametrize(
    "website",
    [
        "",
        "   ",
        "localhost",
        "https://localhost",
        "https://127.0.0.1",
        "http://10.0.0.5:8080/a",
        "https://[::1]/",
        "intranet",
        "https://-bad.example.com",
        "https://bad-.example.com",
        "https://exa_mple.com",
        "https://example.c",
        "https://example.123",
        "https://exa mple.com",
        "https://example..com",
        "https://.example.com",
        "https://[invalid/a",
    ],
)
def test_domain_of_refuses_invalid_addresses(website: str) -> None:
    assert domain_of(website) is None


def test_domain_of_refuses_a_label_longer_than_63_characters() -> None:
    assert domain_of(f"https://{'a' * 63}.com") == f"{'a' * 63}.com"
    assert domain_of(f"https://{'a' * 64}.com") is None


def test_domain_of_refuses_a_host_longer_than_253_characters() -> None:
    long_host = ".".join(["a" * 60] * 5) + ".com"
    assert len(long_host) > 253
    assert domain_of(f"https://{long_host}") is None


def test_domain_of_refuses_a_tld_longer_than_63_characters() -> None:
    assert domain_of(f"https://example.{'a' * 63}") is not None
    assert domain_of(f"https://example.{'a' * 64}") is None


# --- fetch_favicon ------------------------------------------------------------------------------


def test_fetch_favicon_returns_the_image(monkeypatch: pytest.MonkeyPatch) -> None:
    _patch(monkeypatch, Opener(FakeReply(b"\x89PNG-bytes")))
    assert fetch_favicon("https://www.apple.com") == b"\x89PNG-bytes"


def test_fetch_favicon_returns_bytes(monkeypatch: pytest.MonkeyPatch) -> None:
    _patch(monkeypatch, Opener(FakeReply(b"abc")))
    assert type(fetch_favicon("apple.com")) is bytes


def test_fetch_favicon_asks_the_icon_service_for_the_domain(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    opener = _patch(monkeypatch, Opener(FakeReply(b"x")))
    fetch_favicon("https://Www.Apple.com/products")
    [(url, _)] = opener.calls
    parts = urlparse(url)
    assert (parts.scheme, parts.netloc, parts.path) == ("https", "www.google.com", "/s2/favicons")
    assert parse_qs(parts.query) == {"domain": ["www.apple.com"], "sz": ["64"]}


def test_fetch_favicon_uses_the_shared_timeout(monkeypatch: pytest.MonkeyPatch) -> None:
    from equicast_market.config import TIMEOUT_SECONDS

    opener = _patch(monkeypatch, Opener(FakeReply(b"x")))
    fetch_favicon("apple.com")
    assert opener.calls[0][1] == TIMEOUT_SECONDS


def test_fetch_favicon_reads_at_most_the_limit(monkeypatch: pytest.MonkeyPatch) -> None:
    reply = FakeReply(b"x" * (MAX_ICON_BYTES + 500))
    _patch(monkeypatch, Opener(reply))
    result = fetch_favicon("apple.com")
    assert reply.read_sizes == [MAX_ICON_BYTES]
    assert result is not None
    assert len(result) == MAX_ICON_BYTES


def test_fetch_favicon_gives_none_for_an_empty_reply(monkeypatch: pytest.MonkeyPatch) -> None:
    _patch(monkeypatch, Opener(FakeReply(b"")))
    assert fetch_favicon("apple.com") is None


@pytest.mark.parametrize("website", ["", "localhost", "https://127.0.0.1", "not a site"])
def test_fetch_favicon_gives_none_for_an_invalid_address_without_a_request(
    monkeypatch: pytest.MonkeyPatch, website: str
) -> None:
    opener = _patch(monkeypatch, Opener(FakeReply(b"x")))
    assert fetch_favicon(website) is None
    assert opener.calls == []


@pytest.mark.parametrize("error", [OSError("boom"), ConnectionError("reset"), TimeoutError("slow")])
def test_fetch_favicon_wraps_network_errors(
    monkeypatch: pytest.MonkeyPatch, error: OSError
) -> None:
    _patch(monkeypatch, Opener(error=error))
    with pytest.raises(MarketDataError, match="could not fetch the company icon") as caught:
        fetch_favicon("apple.com")
    assert caught.value.__cause__ is error


def test_fetch_favicon_logs_a_warning_on_failure(
    monkeypatch: pytest.MonkeyPatch, caplog: pytest.LogCaptureFixture
) -> None:
    _patch(monkeypatch, Opener(error=OSError("boom")))
    with caplog.at_level(logging.WARNING), pytest.raises(MarketDataError):
        fetch_favicon("https://www.apple.com")
    assert any("www.apple.com" in record.getMessage() for record in caplog.records)


def test_fetch_favicon_does_not_catch_other_errors(monkeypatch: pytest.MonkeyPatch) -> None:
    _patch(monkeypatch, Opener(error=RuntimeError("bug")))
    with pytest.raises(RuntimeError):
        fetch_favicon("apple.com")


def test_fetch_favicon_cannot_be_pointed_at_another_host(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    opener = _patch(monkeypatch, Opener(FakeReply(b"x")))
    tricky: list[Any] = ["https://evil.com@apple.com", "apple.com/?domain=evil.com"]
    for website in tricky:
        fetch_favicon(website)
    for url, _ in opener.calls:
        assert urlparse(url).netloc == "www.google.com"
        assert parse_qs(urlparse(url).query)["domain"] == ["apple.com"]
