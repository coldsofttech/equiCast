"""More hosts tests: remember."""

import json
import threading
from pathlib import Path

import pytest

from equicast_market import _hosts as hosts
from equicast_market._hosts import _allowed_hosts, _hosts_path, _remember_image_hosts
from equicast_market.config._settings import _DEFAULT_HOSTS

from .hosts_helpers import _app_data, _write  # noqa: F401


def _stored_hosts() -> list[str]:
    return json.loads(_hosts_path().read_text(encoding="utf-8"))["hosts"]  # type: ignore[no-any-return]


def test_remember_adds_a_new_host() -> None:
    _remember_image_hosts(["https://cdn.example.com/a.png"])
    assert _stored_hosts() == ["cdn.example.com"]
    assert "cdn.example.com" in _allowed_hosts()


def test_remember_creates_the_missing_folders() -> None:
    assert not _hosts_path().parent.exists()
    _remember_image_hosts(["https://cdn.example.com/a.png"])
    assert _hosts_path().is_file()


def test_remember_stores_hosts_sorted_and_without_duplicates() -> None:
    _remember_image_hosts(
        [
            "https://zeta.example.com/a.png",
            "https://alpha.example.com/a.png",
            "https://zeta.example.com/b.png",
        ]
    )
    assert _stored_hosts() == ["alpha.example.com", "zeta.example.com"]


def test_remember_keeps_earlier_hosts() -> None:
    _remember_image_hosts(["https://one.example.com/a.png"])
    _remember_image_hosts(["https://two.example.com/a.png"])
    assert _stored_hosts() == ["one.example.com", "two.example.com"]


def test_remember_does_not_store_default_hosts() -> None:
    _remember_image_hosts(["https://media.zenfs.com/a.png", "https://new.example.com/a.png"])
    assert _stored_hosts() == ["new.example.com"]


def test_remember_does_not_write_when_nothing_is_new() -> None:
    _remember_image_hosts(["https://media.zenfs.com/a.png", "https://s.yimg.com/b.png"])
    assert not _hosts_path().exists()


def test_remember_does_not_rewrite_when_hosts_are_already_stored() -> None:
    _remember_image_hosts(["https://cdn.example.com/a.png"])
    before = _hosts_path().stat().st_mtime_ns
    _remember_image_hosts(["https://cdn.example.com/other.png"])
    assert _hosts_path().stat().st_mtime_ns == before


def test_remember_skips_unsafe_and_empty_addresses() -> None:
    _remember_image_hosts(
        ["", "http://plain.example.com/a.png", "https://127.0.0.1/a.png", "https://localhost/a"]
    )
    assert not _hosts_path().exists()


def test_remember_accepts_any_iterable() -> None:
    _remember_image_hosts(url for url in ["https://gen.example.com/a.png"])
    assert _stored_hosts() == ["gen.example.com"]


def test_remember_with_no_urls_writes_nothing() -> None:
    _remember_image_hosts([])
    assert not _hosts_path().exists()


def test_remember_leaves_no_temp_file() -> None:
    _remember_image_hosts(["https://cdn.example.com/a.png"])
    assert [p.name for p in _hosts_path().parent.iterdir()] == ["news.json"]


def test_remember_replaces_a_broken_file() -> None:
    _write(_hosts_path(), "not json")
    _remember_image_hosts(["https://cdn.example.com/a.png"])
    assert _stored_hosts() == ["cdn.example.com"]


def test_remember_drops_non_string_stored_entries() -> None:
    _write(_hosts_path(), json.dumps({"hosts": ["old.example.com", 7]}))
    _remember_image_hosts(["https://new.example.com/a.png"])
    assert _stored_hosts() == ["new.example.com", "old.example.com"]


def test_remember_never_raises_when_the_file_cannot_be_written(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    def refuse(self: Path, *args: object, **kwargs: object) -> None:
        raise PermissionError("read-only")

    monkeypatch.setattr(Path, "write_text", refuse)
    _remember_image_hosts(["https://cdn.example.com/a.png"])
    assert _allowed_hosts() == frozenset(_DEFAULT_HOSTS)


def test_remember_never_raises_when_the_folder_cannot_be_created(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    def refuse(self: Path, *args: object, **kwargs: object) -> None:
        raise OSError("no space")

    monkeypatch.setattr(Path, "mkdir", refuse)
    _remember_image_hosts(["https://cdn.example.com/a.png"])
    assert not _hosts_path().exists()


def test_remember_is_safe_across_threads() -> None:
    urls = [f"https://h{i}.example.com/a.png" for i in range(20)]
    threads = [threading.Thread(target=_remember_image_hosts, args=([url],)) for url in urls]
    for thread in threads:
        thread.start()
    for thread in threads:
        thread.join()
    assert _allowed_hosts() == frozenset(_DEFAULT_HOSTS) | {f"h{i}.example.com" for i in range(20)}


def test_lock_is_created_once() -> None:
    assert hasattr(hosts._lock(), "acquire")
    assert hosts._lock() is hosts._lock()
