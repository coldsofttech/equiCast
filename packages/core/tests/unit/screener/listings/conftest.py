from collections.abc import Iterator
from pathlib import Path

import pytest

from equicast.screener._listings import _catalog


@pytest.fixture(autouse=True)
def _no_extra_listings() -> Iterator[None]:
    _catalog.set_extra_listings([])
    yield
    _catalog.set_extra_listings([])


def _bundled(directory: Path, monkeypatch: pytest.MonkeyPatch, files: dict[str, str]) -> None:
    """Point the catalog at a folder holding the given ``folder/file.toml`` files."""
    for name, text in files.items():
        path = directory / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text, encoding="utf-8")
    monkeypatch.setattr(_catalog, "_BUNDLED_DIRECTORY", directory)
