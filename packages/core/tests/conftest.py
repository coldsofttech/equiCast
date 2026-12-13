from collections.abc import Iterator
from typing import Any

import pytest


def pytest_collection_modifyitems(items: list[pytest.Item]) -> None:
    """Mark every test in an ``integration`` folder as an integration test."""
    for item in items:
        if "integration" in item.path.parts:
            item.add_marker(pytest.mark.integration)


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
