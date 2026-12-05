"""Tests for compressing the larger values the disk cache keeps."""

import sqlite3
from contextlib import closing
from pathlib import Path

import pytest

from equicast_market.cache import COMPRESS_FROM, MODE_ZLIB, DiskStore

pytest.importorskip("diskcache")

BIG = [f"2026-01-{day:02d}:{day * 1.5}" for day in range(1, 29)] * 40


def _modes(directory: Path) -> list[int]:
    with closing(sqlite3.connect(directory / "cache.db")) as connection:
        return [row[0] for row in connection.execute("SELECT mode FROM Cache ORDER BY rowid")]


def _stored_bytes(directory: Path) -> int:
    return sum(path.stat().st_size for path in directory.rglob("*.val"))


def test_a_large_value_comes_back_as_it_was(tmp_path: Path) -> None:
    store = DiskStore(str(tmp_path))
    store.set(("k", 1), BIG)
    assert store.get(("k", 1)) == BIG


def test_a_large_value_is_stored_compressed(tmp_path: Path) -> None:
    big = BIG * 20  # large enough to be kept as a file
    store = DiskStore(str(tmp_path))
    store.set("k", big)
    assert _modes(tmp_path) == [MODE_ZLIB]
    assert _stored_bytes(tmp_path) < len(repr(big)) // 3


def test_a_small_value_is_not_compressed(tmp_path: Path) -> None:
    store = DiskStore(str(tmp_path))
    store.set("k", ("a", 1))
    assert store.get("k") == ("a", 1)
    assert MODE_ZLIB not in _modes(tmp_path)


def test_a_value_just_under_the_limit_is_not_compressed(tmp_path: Path) -> None:
    import pickle

    value = "x" * (COMPRESS_FROM - 100)
    assert len(pickle.dumps([value])) < COMPRESS_FROM
    store = DiskStore(str(tmp_path))
    store.set("k", [value])
    assert MODE_ZLIB not in _modes(tmp_path)
    assert store.get("k") == [value]


def test_bytes_text_and_numbers_are_left_alone(tmp_path: Path) -> None:
    store = DiskStore(str(tmp_path))
    for number, value in enumerate([b"\x89PNG" * 500, "text " * 500, 7, 1.5]):
        store.set(number, value)
        assert store.get(number) == value
    assert MODE_ZLIB not in _modes(tmp_path)


def test_data_that_does_not_shrink_is_stored_plain(tmp_path: Path) -> None:
    import os

    noise = [os.urandom(64) for _ in range(40)]
    store = DiskStore(str(tmp_path))
    store.set("k", noise)
    assert MODE_ZLIB not in _modes(tmp_path)
    assert store.get("k") == noise


def test_an_entry_written_before_compression_is_still_read(tmp_path: Path) -> None:
    from diskcache import Cache  # type: ignore[import-untyped]

    with Cache(str(tmp_path)) as old:  # the plain disk an older version used
        old.set("k", BIG)
    assert MODE_ZLIB not in _modes(tmp_path)
    assert DiskStore(str(tmp_path)).get("k") == BIG


def test_old_and_new_entries_live_side_by_side(tmp_path: Path) -> None:
    from diskcache import Cache

    with Cache(str(tmp_path)) as old:
        old.set("old", BIG)
    store = DiskStore(str(tmp_path))
    store.set("new", BIG)
    assert (store.get("old"), store.get("new")) == (BIG, BIG)
    assert _modes(tmp_path) == [4, MODE_ZLIB]


def test_a_compressed_entry_can_be_replaced_and_cleared(tmp_path: Path) -> None:
    store = DiskStore(str(tmp_path))
    store.set("k", BIG)
    store.set("k", ["small"])
    assert store.get("k") == ["small"]
    store.set("k", BIG)
    store.clear()
    assert store.get("k") is None
