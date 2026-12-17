"""Tests for the cache kept in the market database, and for compressing its larger values."""

import sqlite3
from contextlib import closing
from pathlib import Path

from equicast.market._cache import _COMPRESS_FROM, _ZLIB, _DbStore

BIG = [f"2026-01-{day:02d}:{day * 1.5}" for day in range(1, 29)] * 40


def _values(directory: Path) -> list[bytes]:
    with closing(sqlite3.connect(directory / "market.db")) as connection:
        return [row[0] for row in connection.execute("SELECT value FROM cache ORDER BY rowid")]


def test_a_large_value_comes_back_as_it_was(tmp_path: Path) -> None:
    store = _DbStore(tmp_path)
    store._set(("k", 1), BIG)
    assert store._get(("k", 1)) == BIG


def test_a_large_value_is_stored_compressed(tmp_path: Path) -> None:
    store = _DbStore(tmp_path)
    store._set("k", BIG)
    (value,) = _values(tmp_path)
    assert value[:1] == _ZLIB
    assert len(value) < len(repr(BIG)) // 3


def test_a_small_value_is_not_compressed(tmp_path: Path) -> None:
    store = _DbStore(tmp_path)
    store._set("k", ("a", 1))
    assert store._get("k") == ("a", 1)
    assert _values(tmp_path)[0][:1] != _ZLIB


def test_a_value_just_under_the_limit_is_not_compressed(tmp_path: Path) -> None:
    import pickle

    value = "x" * (_COMPRESS_FROM - 100)
    assert len(pickle.dumps([value])) < _COMPRESS_FROM
    store = _DbStore(tmp_path)
    store._set("k", [value])
    assert _values(tmp_path)[0][:1] != _ZLIB
    assert store._get("k") == [value]


def test_data_that_does_not_shrink_is_stored_plain(tmp_path: Path) -> None:
    import os

    noise = [os.urandom(64) for _ in range(40)]
    store = _DbStore(tmp_path)
    store._set("k", noise)
    assert _values(tmp_path)[0][:1] != _ZLIB
    assert store._get("k") == noise


def test_a_value_can_be_replaced_and_cleared(tmp_path: Path) -> None:
    store = _DbStore(tmp_path)
    store._set("k", BIG)
    store._set("k", ["small"])
    assert store._get("k") == ["small"]
    store._clear()
    assert store._get("k") is None


def test_the_database_is_created_at_once(tmp_path: Path) -> None:
    _DbStore(tmp_path / "new")
    assert (tmp_path / "new" / "market.db").is_file()


def test_a_missing_key_gives_none(tmp_path: Path) -> None:
    assert _DbStore(tmp_path)._get("missing") is None


def test_an_expired_value_is_not_returned(tmp_path: Path) -> None:
    store = _DbStore(tmp_path)
    store._set("key", "value", expire=-1)
    assert store._get("key") is None
    assert _values(tmp_path) == []


def test_a_value_without_expiry_is_kept(tmp_path: Path) -> None:
    store = _DbStore(tmp_path)
    store._set("key", "value")
    assert store._get("key") == "value"


def test_the_old_cache_folder_is_removed(tmp_path: Path) -> None:
    (tmp_path / "cache.db").write_text("old")
    (tmp_path / "ab").mkdir()
    (tmp_path / "ab" / "x.val").write_text("old")
    _DbStore(tmp_path)
    assert not (tmp_path / "cache.db").exists()
    assert not (tmp_path / "ab").exists()
    assert (tmp_path / "market.db").is_file()


def test_a_deleted_database_is_rebuilt(tmp_path: Path) -> None:
    store = _DbStore(tmp_path)
    store._set("key", "value")
    (tmp_path / "market.db").unlink()
    assert store._get("key") is None
    store._set("key", "again")
    assert store._get("key") == "again"


def test_close_leaves_the_store_usable(tmp_path: Path) -> None:
    store = _DbStore(tmp_path)
    store._set("key", "value")
    store._close()
    assert store._get("key") == "value"
