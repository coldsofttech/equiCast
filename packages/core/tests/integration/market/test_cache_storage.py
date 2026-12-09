"""What the cache keeps on disk: per folder, compressed and tied to a version."""

import sqlite3
from collections.abc import Callable
from contextlib import closing
from pathlib import Path
from typing import Any

import pytest

from equicast.market._cache import _CACHE_VERSION, _MODE_ZLIB
from equicast.market.providers import Provider, create_provider

from .world import World


def test_separate_folders_do_not_share_answers(world: World, tmp_path: Path) -> None:
    first = create_provider(Provider.YAHOO_FINANCE, tmp_path / "first")
    second = create_provider(Provider.YAHOO_FINANCE, tmp_path / "second")
    first.history("AAPL")
    second.history("AAPL")
    assert world.count("history", "AAPL") == 2


def test_a_large_history_is_compressed_and_read_back(
    make_market: Callable[..., Any], world: World, cache_dir: Path
) -> None:
    bars = make_market().history("AAPL")
    with closing(sqlite3.connect(cache_dir / "cache.db")) as db:
        modes = [mode for (mode,) in db.execute("SELECT mode FROM Cache")]
    assert modes == [_MODE_ZLIB]
    assert make_market().history("AAPL") == bars
    assert world.count("history", "AAPL") == 1


def test_a_new_cache_version_fetches_again(
    make_market: Callable[..., Any], world: World, monkeypatch: pytest.MonkeyPatch
) -> None:
    make_market().history("AAPL")
    monkeypatch.setattr("equicast.market._cache._lookup._CACHE_VERSION", _CACHE_VERSION + 1)
    make_market().history("AAPL")
    assert world.count("history", "AAPL") == 2
