from collections.abc import Iterator
from pathlib import Path

import pytest

from equicast_api.config import get_settings
from equicast_api.routers.v1.accounts import get_user_store


def pytest_collection_modifyitems(items: list[pytest.Item]) -> None:
    """Mark every test in an ``integration`` folder (core, cli, api, ui) as an integration test."""
    for item in items:
        if "integration" in item.path.parts:
            item.add_marker(pytest.mark.integration)


@pytest.fixture(autouse=True)
def _fresh_state(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> Iterator[None]:
    """Give every test new settings and an empty user store in a temporary app data folder, with no API key needed."""
    monkeypatch.setenv("LOCALAPPDATA", str(tmp_path))
    monkeypatch.setenv("EXAMPLE_API_AUTH_MODE", "none")
    monkeypatch.delenv("EXAMPLE_API_API_KEYS", raising=False)
    get_settings.cache_clear()
    get_user_store.cache_clear()
    yield
    get_settings.cache_clear()
    get_user_store.cache_clear()
