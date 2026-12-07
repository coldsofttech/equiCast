import json
from pathlib import Path

import pytest

from equicast_market._hosts import _allowed_hosts, _host_of, _hosts_path
from equicast_market.config._settings import _DEFAULT_HOSTS

from .hosts_helpers import _app_data, _write  # noqa: F401


def test_hosts_path_is_under_local_app_data(tmp_path: Path) -> None:
    assert _hosts_path() == tmp_path / "ColdSoft Technologies" / "equiCast" / "config" / "news.json"


def test_hosts_path_falls_back_to_home_without_local_app_data(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    monkeypatch.delenv("LOCALAPPDATA")
    monkeypatch.setattr(Path, "home", lambda: tmp_path / "home")
    assert _hosts_path() == (
        tmp_path / "home" / ".local" / "share" / "ColdSoft Technologies" / "equiCast"
        / "config" / "news.json"
    )  # fmt: skip


def test_hosts_path_treats_empty_local_app_data_as_unset(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    monkeypatch.setenv("LOCALAPPDATA", "")
    monkeypatch.setattr(Path, "home", lambda: tmp_path / "home")
    assert _hosts_path().is_relative_to(tmp_path / "home" / ".local" / "share")


def test_default_hosts_are_yahoo_thumbnail_hosts() -> None:
    assert _DEFAULT_HOSTS == ("media.zenfs.com", "s.yimg.com")


@pytest.mark.parametrize(
    ("url", "host"),
    [
        ("https://media.zenfs.com/a.png", "media.zenfs.com"),
        ("https://S.YIMG.com/a/b.jpg?x=1#frag", "s.yimg.com"),
        ("https://example.com", "example.com"),
        ("https://example.com:8443/a", "example.com"),
        ("https://user:pw@example.com/a", "example.com"),
        ("https://example.com./a", "example.com"),
        ("HTTPS://Example.COM/a", "example.com"),
    ],
)
def test_host_of_returns_the_lowercase_host(url: str, host: str) -> None:
    assert _host_of(url) == host


@pytest.mark.parametrize(
    "url",
    [
        "http://example.com/a.png",
        "ftp://example.com/a.png",
        "//example.com/a.png",
        "example.com/a.png",
        "https://",
        "https:///path",
        "https://localhost/a",
        "https://LOCALHOST:8080/a",
        "https://127.0.0.1/a",
        "https://10.0.0.5:8443/a",
        "https://[::1]/a",
        "https://[2001:db8::1]/a",
        "",
        "not a url",
        "data:image/png;base64,AAAA",
    ],
)
def test_host_of_refuses_unsafe_or_malformed_addresses(url: str) -> None:
    assert _host_of(url) is None


def test_host_of_refuses_an_unparsable_address() -> None:
    assert _host_of("https://[invalid/a") is None


def test_allowed_hosts_defaults_when_no_file_exists() -> None:
    assert _allowed_hosts() == frozenset(_DEFAULT_HOSTS)


def test_allowed_hosts_returns_a_frozenset() -> None:
    assert isinstance(_allowed_hosts(), frozenset)


def test_allowed_hosts_adds_stored_hosts() -> None:
    _write(_hosts_path(), json.dumps({"hosts": ["cdn.example.com"]}))
    assert _allowed_hosts() == frozenset(_DEFAULT_HOSTS) | {"cdn.example.com"}


@pytest.mark.parametrize(
    "content",
    [
        "not json",
        "",
        "[]",
        "null",
        '"text"',
        "{}",
        '{"hosts": "cdn.example.com"}',
        '{"hosts": null}',
        '{"hosts": {"a": 1}}',
    ],
)
def test_allowed_hosts_ignores_a_broken_file(content: str) -> None:
    _write(_hosts_path(), content)
    assert _allowed_hosts() == frozenset(_DEFAULT_HOSTS)


def test_allowed_hosts_ignores_non_string_entries() -> None:
    _write(_hosts_path(), json.dumps({"hosts": ["cdn.example.com", 5, None, ["x"]]}))
    assert _allowed_hosts() == frozenset(_DEFAULT_HOSTS) | {"cdn.example.com"}


def test_allowed_hosts_ignores_a_directory_in_place_of_the_file() -> None:
    _hosts_path().mkdir(parents=True)
    assert _allowed_hosts() == frozenset(_DEFAULT_HOSTS)
