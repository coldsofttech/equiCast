"""A throwaway data folder, so that a test run never touches your own accounts and holdings."""

from __future__ import annotations

import os
from typing import TYPE_CHECKING

import pytest

if TYPE_CHECKING:
    from pathlib import Path


@pytest.fixture(scope="session")
def workspace(tmp_path_factory: pytest.TempPathFactory) -> Path:
    """The folder the app under test uses in place of ``%LOCALAPPDATA%``."""
    return tmp_path_factory.mktemp("equicast")


def isolated_env(root: Path) -> dict[str, str]:
    """This process's environment, with the app's data and settings pointed away from yours."""
    env = {k: v for k, v in os.environ.items() if not k.upper().startswith("EQUICAST_")}
    env["LOCALAPPDATA"] = str(root)
    return env
