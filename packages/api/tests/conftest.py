from collections.abc import Iterator
from pathlib import Path
from typing import Any

import pytest


def pytest_collection_modifyitems(items: list[pytest.Item]) -> None:
    """Mark every test in an ``integration`` folder as an integration test."""
    for item in items:
        if "integration" in item.path.parts:
            item.add_marker(pytest.mark.integration)


def _clear_caches() -> None:
    from equicast_api._config import get_settings
    from equicast_api._routers._v1._market._common import (
        _SYNCS,
        _shared_workspace,
        _workspace,
    )
    from equicast_api._routers._v1._users._accounts._valued_cache import _clear
    from equicast_api._sessions._deps import get_equicast, get_registry

    get_settings.cache_clear()
    get_equicast.cache_clear()
    get_registry.cache_clear()
    _workspace.cache_clear()
    _shared_workspace.cache_clear()
    _SYNCS.clear()
    _clear()


@pytest.fixture(autouse=True)
def _fresh_state(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> Iterator[None]:
    """Give every test new settings and an empty app data folder, with no API key needed."""
    monkeypatch.setenv("LOCALAPPDATA", str(tmp_path))
    monkeypatch.setenv("EQUICAST_API_AUTH_MODE", "none")
    monkeypatch.delenv("EQUICAST_API_API_KEYS", raising=False)
    _clear_caches()
    yield
    _clear_caches()


@pytest.fixture(autouse=True, scope="session")
def _no_disk_sync() -> Iterator[None]:
    """Don't wait for SQLite to reach the disk: test databases are thrown away, and it is slow
    on Windows."""
    from sqlalchemy import event
    from sqlalchemy.engine import Engine

    def _off(connection: Any, record: object) -> None:
        connection.execute("PRAGMA synchronous=OFF")

    event.listen(Engine, "connect", _off)
    yield
    event.remove(Engine, "connect", _off)
