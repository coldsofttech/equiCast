"""Tests for looking up an import run that does not exist."""

from __future__ import annotations

from pathlib import Path

import pytest

from equicast._imports._store import _ImportStore
from equicast.errors import UnknownImportError


@pytest.fixture
def store(tmp_path: Path) -> _ImportStore:
    return _ImportStore(tmp_path / "runs.db")


def test_unknown_run_holdings_raises(store: _ImportStore) -> None:
    with pytest.raises(UnknownImportError):
        store.run_holdings(1, 99)


def test_unknown_run_trades_raises(store: _ImportStore) -> None:
    with pytest.raises(UnknownImportError):
        store.run_trades(1, 99)


def test_runs_is_empty_without_imports(store: _ImportStore) -> None:
    assert store.runs(1) == ([], 0)
