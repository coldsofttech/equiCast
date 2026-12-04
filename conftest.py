from collections.abc import Iterator
from pathlib import Path

import pytest


def pytest_collection_modifyitems(items: list[pytest.Item]) -> None:
    """Mark every test in an ``integration`` folder (core, cli, api, ui) as an integration test."""
    for item in items:
        if "integration" in item.path.parts:
            item.add_marker(pytest.mark.integration)


def _clear_caches() -> None:
    try:
        from equicast_api.config import get_settings
        from equicast_api.routers.v1.logs import get_app_settings
        from equicast_api.routers.v1.market.common import (
            _market_search,
            get_screener_store,
            get_screener_sync,
        )
        from equicast_api.routers.v1.users.users import get_user_store
    except ImportError:  # the API is optional: a package tested on its own does not have it
        return
    get_settings.cache_clear()
    get_app_settings.cache_clear()
    get_user_store.cache_clear()
    get_screener_store.cache_clear()
    get_screener_sync.cache_clear()
    _market_search.cache_clear()


@pytest.fixture(autouse=True)
def _fresh_state(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> Iterator[None]:
    """Give every test new settings and an empty user store in a temporary app data folder, with no API key needed."""
    monkeypatch.setenv("LOCALAPPDATA", str(tmp_path))
    monkeypatch.setenv("EQUICAST_API_AUTH_MODE", "none")
    monkeypatch.delenv("EQUICAST_API_API_KEYS", raising=False)
    _clear_caches()
    yield
    _clear_caches()
