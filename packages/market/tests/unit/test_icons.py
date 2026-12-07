import pytest

from equicast_market._icons import _domain_of
from equicast_market.config._settings import _FAVICON_URL, _MAX_ICON_BYTES


def test_favicon_url_is_https_and_takes_a_domain() -> None:
    assert _FAVICON_URL.startswith("https://")
    assert "{domain}" in _FAVICON_URL


def test_max_icon_bytes_is_a_sensible_limit() -> None:
    assert 0 < _MAX_ICON_BYTES <= 1_000_000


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
    assert _domain_of(website) == domain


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
    assert _domain_of(website) is None


def test_domain_of_refuses_a_label_longer_than_63_characters() -> None:
    assert _domain_of(f"https://{'a' * 63}.com") == f"{'a' * 63}.com"
    assert _domain_of(f"https://{'a' * 64}.com") is None


def test_domain_of_refuses_a_host_longer_than_253_characters() -> None:
    long_host = ".".join(["a" * 60] * 5) + ".com"
    assert len(long_host) > 253
    assert _domain_of(f"https://{long_host}") is None


def test_domain_of_refuses_a_tld_longer_than_63_characters() -> None:
    assert _domain_of(f"https://example.{'a' * 63}") is not None
    assert _domain_of(f"https://example.{'a' * 64}") is None
