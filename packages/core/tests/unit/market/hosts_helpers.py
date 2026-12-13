"""Helpers shared by the hosts tests."""

from pathlib import Path

import pytest


@pytest.fixture(autouse=True)
def _app_data(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Path:
    """Point the hosts file at a temporary folder so no test touches the real one."""
    monkeypatch.setenv("LOCALAPPDATA", str(tmp_path))
    return tmp_path


def _write(path: Path, content: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(content, encoding="utf-8")
