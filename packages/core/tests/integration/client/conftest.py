"""Fixtures for tests that drive the public client."""

from __future__ import annotations

from typing import TYPE_CHECKING, Any

import pytest

if TYPE_CHECKING:
    from pathlib import Path


# --- a logged-in session on the public client
@pytest.fixture
def client(db_path: Path) -> Any:
    from equicast import EquiCast

    return EquiCast(db_path)


@pytest.fixture
def session(client: Any) -> Any:
    client.register("alice", "correct horse")
    return client.login("alice", "correct horse")
