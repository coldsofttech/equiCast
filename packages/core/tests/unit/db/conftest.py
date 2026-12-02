from pathlib import Path

import pytest

from equicast.db import Database


@pytest.fixture
def database(tmp_path: Path) -> Database:
    return Database(tmp_path / "test.db")
