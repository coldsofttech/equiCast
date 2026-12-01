import json
import threading
from pathlib import Path

import pytest

from equicast_market import hosts
from equicast_market.config.settings import DEFAULT_HOSTS
from equicast_market.hosts import (
    allowed_hosts,
    host_of,
    hosts_path,
    remember_image_hosts,
)


@pytest.fixture(autouse=True)
def _app_data(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Path:
    """Point the hosts file at a temporary folder so no test touches the real one."""
    monkeypatch.setenv("LOCALAPPDATA", str(tmp_path))
    return tmp_path


def _write(path: Path, content: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(content, encoding="utf-8")


# --- hosts_path ---------------------------------------------------------------------------------


def test_hosts_path_is_under_local_app_data(tmp_path: Path) -> None:
    assert hosts_path() == tmp_path / "ColdSoft Technologies" / "equiCast" / "config" / "news.json"


def test_hosts_path_falls_back_to_home_without_local_app_data(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    monkeypatch.delenv("LOCALAPPDATA")
    monkeypatch.setattr(Path, "home", lambda: tmp_path / "home")
    assert hosts_path() == (
        tmp_path / "home" / ".local" / "share" / "ColdSoft Technologies" / "equiCast"
        / "config" / "news.json"
    )  # fmt: skip


def test_hosts_path_treats_empty_local_app_data_as_unset(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    monkeypatch.setenv("LOCALAPPDATA", "")
    monkeypatch.setattr(Path, "home", lambda: tmp_path / "home")
    assert hosts_path().is_relative_to(tmp_path / "home" / ".local" / "share")


def test_default_hosts_are_yahoo_thumbnail_hosts() -> None:
    assert DEFAULT_HOSTS == ("media.zenfs.com", "s.yimg.com")


# --- host_of ------------------------------------------------------------------------------------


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
    assert host_of(url) == host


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
    assert host_of(url) is None


def test_host_of_refuses_an_unparsable_address() -> None:
    assert host_of("https://[invalid/a") is None


# --- allowed_hosts ------------------------------------------------------------------------------


def test_allowed_hosts_defaults_when_no_file_exists() -> None:
    assert allowed_hosts() == frozenset(DEFAULT_HOSTS)


def test_allowed_hosts_returns_a_frozenset() -> None:
    assert isinstance(allowed_hosts(), frozenset)


def test_allowed_hosts_adds_stored_hosts() -> None:
    _write(hosts_path(), json.dumps({"hosts": ["cdn.example.com"]}))
    assert allowed_hosts() == frozenset(DEFAULT_HOSTS) | {"cdn.example.com"}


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
    _write(hosts_path(), content)
    assert allowed_hosts() == frozenset(DEFAULT_HOSTS)


def test_allowed_hosts_ignores_non_string_entries() -> None:
    _write(hosts_path(), json.dumps({"hosts": ["cdn.example.com", 5, None, ["x"]]}))
    assert allowed_hosts() == frozenset(DEFAULT_HOSTS) | {"cdn.example.com"}


def test_allowed_hosts_ignores_a_directory_in_place_of_the_file() -> None:
    hosts_path().mkdir(parents=True)
    assert allowed_hosts() == frozenset(DEFAULT_HOSTS)


# --- remember_image_hosts -----------------------------------------------------------------------


def _stored_hosts() -> list[str]:
    return json.loads(hosts_path().read_text(encoding="utf-8"))["hosts"]  # type: ignore[no-any-return]


def test_remember_adds_a_new_host() -> None:
    remember_image_hosts(["https://cdn.example.com/a.png"])
    assert _stored_hosts() == ["cdn.example.com"]
    assert "cdn.example.com" in allowed_hosts()


def test_remember_creates_the_missing_folders() -> None:
    assert not hosts_path().parent.exists()
    remember_image_hosts(["https://cdn.example.com/a.png"])
    assert hosts_path().is_file()


def test_remember_stores_hosts_sorted_and_without_duplicates() -> None:
    remember_image_hosts(
        [
            "https://zeta.example.com/a.png",
            "https://alpha.example.com/a.png",
            "https://zeta.example.com/b.png",
        ]
    )
    assert _stored_hosts() == ["alpha.example.com", "zeta.example.com"]


def test_remember_keeps_earlier_hosts() -> None:
    remember_image_hosts(["https://one.example.com/a.png"])
    remember_image_hosts(["https://two.example.com/a.png"])
    assert _stored_hosts() == ["one.example.com", "two.example.com"]


def test_remember_does_not_store_default_hosts() -> None:
    remember_image_hosts(["https://media.zenfs.com/a.png", "https://new.example.com/a.png"])
    assert _stored_hosts() == ["new.example.com"]


def test_remember_does_not_write_when_nothing_is_new() -> None:
    remember_image_hosts(["https://media.zenfs.com/a.png", "https://s.yimg.com/b.png"])
    assert not hosts_path().exists()


def test_remember_does_not_rewrite_when_hosts_are_already_stored() -> None:
    remember_image_hosts(["https://cdn.example.com/a.png"])
    before = hosts_path().stat().st_mtime_ns
    remember_image_hosts(["https://cdn.example.com/other.png"])
    assert hosts_path().stat().st_mtime_ns == before


def test_remember_skips_unsafe_and_empty_addresses() -> None:
    remember_image_hosts(
        ["", "http://plain.example.com/a.png", "https://127.0.0.1/a.png", "https://localhost/a"]
    )
    assert not hosts_path().exists()


def test_remember_accepts_any_iterable() -> None:
    remember_image_hosts(url for url in ["https://gen.example.com/a.png"])
    assert _stored_hosts() == ["gen.example.com"]


def test_remember_with_no_urls_writes_nothing() -> None:
    remember_image_hosts([])
    assert not hosts_path().exists()


def test_remember_leaves_no_temp_file() -> None:
    remember_image_hosts(["https://cdn.example.com/a.png"])
    assert [p.name for p in hosts_path().parent.iterdir()] == ["news.json"]


def test_remember_replaces_a_broken_file() -> None:
    _write(hosts_path(), "not json")
    remember_image_hosts(["https://cdn.example.com/a.png"])
    assert _stored_hosts() == ["cdn.example.com"]


def test_remember_drops_non_string_stored_entries() -> None:
    _write(hosts_path(), json.dumps({"hosts": ["old.example.com", 7]}))
    remember_image_hosts(["https://new.example.com/a.png"])
    assert _stored_hosts() == ["new.example.com", "old.example.com"]


def test_remember_never_raises_when_the_file_cannot_be_written(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    def refuse(self: Path, *args: object, **kwargs: object) -> None:
        raise PermissionError("read-only")

    monkeypatch.setattr(Path, "write_text", refuse)
    remember_image_hosts(["https://cdn.example.com/a.png"])
    assert allowed_hosts() == frozenset(DEFAULT_HOSTS)


def test_remember_never_raises_when_the_folder_cannot_be_created(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    def refuse(self: Path, *args: object, **kwargs: object) -> None:
        raise OSError("no space")

    monkeypatch.setattr(Path, "mkdir", refuse)
    remember_image_hosts(["https://cdn.example.com/a.png"])
    assert not hosts_path().exists()


def test_remember_is_safe_across_threads() -> None:
    urls = [f"https://h{i}.example.com/a.png" for i in range(20)]
    threads = [threading.Thread(target=remember_image_hosts, args=([url],)) for url in urls]
    for thread in threads:
        thread.start()
    for thread in threads:
        thread.join()
    assert allowed_hosts() == frozenset(DEFAULT_HOSTS) | {f"h{i}.example.com" for i in range(20)}


def test_lock_is_created_once() -> None:
    assert hasattr(hosts._lock(), "acquire")
    assert hosts._lock() is hosts._lock()
