from pathlib import Path

import pytest


@pytest.fixture(autouse=True)
def _app_data_folder(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    """Keep the news image hosts a test learns in a temporary folder, not the user's own."""
    monkeypatch.setenv("LOCALAPPDATA", str(tmp_path))
