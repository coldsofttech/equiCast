"""Tests for compressing the larger values the disk cache keeps."""

import sqlite3
from contextlib import closing
from pathlib import Path

import pytest

from equicast.market._cache import _COMPRESS_FROM, _MODE_ZLIB, _DiskStore

pytest.importorskip("diskcache")

BIG = [f"2026-01-{day:02d}:{day * 1.5}" for day in range(1, 29)] * 40


def _modes(directory: Path) -> list[int]:
    with closing(sqlite3.connect(directory / "cache.db")) as connection:
        return [row[0] for row in connection.execute("SELECT mode FROM Cache ORDER BY rowid")]


def _stored_bytes(directory: Path) -> int:
    return sum(path.stat().st_size for path in directory.rglob("*.val"))


def test_a_large_value_comes_back_as_it_was(tmp_path: Path) -> None:
    store = _DiskStore(str(tmp_path))
    store._set(("k", 1), BIG)
    assert store._get(("k", 1)) == BIG


def test_a_large_value_is_stored_compressed(tmp_path: Path) -> None:
    big = BIG * 20  # large enough to be kept as a file
    store = _DiskStore(str(tmp_path))
    store._set("k", big)
    assert _modes(tmp_path) == [_MODE_ZLIB]
    assert _stored_bytes(tmp_path) < len(repr(big)) // 3


def test_a_small_value_is_not_compressed(tmp_path: Path) -> None:
    store = _DiskStore(str(tmp_path))
    store._set("k", ("a", 1))
    assert store._get("k") == ("a", 1)
    assert _MODE_ZLIB not in _modes(tmp_path)


def test_a_value_just_under_the_limit_is_not_compressed(tmp_path: Path) -> None:
    import pickle

    value = "x" * (_COMPRESS_FROM - 100)
    assert len(pickle.dumps([value])) < _COMPRESS_FROM
    store = _DiskStore(str(tmp_path))
    store._set("k", [value])
    assert _MODE_ZLIB not in _modes(tmp_path)
    assert store._get("k") == [value]


def test_bytes_text_and_numbers_are_left_alone(tmp_path: Path) -> None:
    store = _DiskStore(str(tmp_path))
    for number, value in enumerate([b"\x89PNG" * 500, "text " * 500, 7, 1.5]):
        store._set(number, value)
        assert store._get(number) == value
    assert _MODE_ZLIB not in _modes(tmp_path)


def test_data_that_does_not_shrink_is_stored_plain(tmp_path: Path) -> None:
    import os

    noise = [os.urandom(64) for _ in range(40)]
    store = _DiskStore(str(tmp_path))
    store._set("k", noise)
    assert _MODE_ZLIB not in _modes(tmp_path)
    assert store._get("k") == noise


def test_an_entry_written_before_compression_is_still_read(tmp_path: Path) -> None:
    from diskcache import Cache  # type: ignore[import-untyped]

    with Cache(str(tmp_path)) as old:  # the plain disk an older version used
        old.set("k", BIG)
    assert _MODE_ZLIB not in _modes(tmp_path)
    assert _DiskStore(str(tmp_path))._get("k") == BIG


def test_old_and_new_entries_live_side_by_side(tmp_path: Path) -> None:
    from diskcache import Cache

    with Cache(str(tmp_path)) as old:
        old.set("old", BIG)
    store = _DiskStore(str(tmp_path))
    store._set("new", BIG)
    assert (store._get("old"), store._get("new")) == (BIG, BIG)
    assert _modes(tmp_path) == [4, _MODE_ZLIB]


def test_a_compressed_entry_can_be_replaced_and_cleared(tmp_path: Path) -> None:
    store = _DiskStore(str(tmp_path))
    store._set("k", BIG)
    store._set("k", ["small"])
    assert store._get("k") == ["small"]
    store._set("k", BIG)
    store._clear()
    assert store._get("k") is None


def test_the_folder_is_created_at_once(tmp_path: Path) -> None:
    _DiskStore(str(tmp_path / "new"))
    assert (tmp_path / "new").is_dir()


def test_a_missing_key_gives_none(tmp_path: Path) -> None:
    assert _DiskStore(str(tmp_path))._get("missing") is None


def test_an_expired_value_is_not_returned(tmp_path: Path) -> None:
    store = _DiskStore(str(tmp_path))
    store._set("key", "value", expire=-1)
    assert store._get("key") is None


def test_close_leaves_the_store_usable(tmp_path: Path) -> None:
    store = _DiskStore(str(tmp_path))
    store._set("key", "value")
    store._close()
    assert store._get("key") == "value"
