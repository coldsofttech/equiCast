"""A signed-in account of its own for each test, as most of them import something."""

from __future__ import annotations

from typing import TYPE_CHECKING

import pytest

from tests.e2e.fixtures.pause import pause_after_test

if TYPE_CHECKING:
    from playwright.sync_api import Page

    from tests.e2e.fixtures.app import _App

__all__ = ["pause_after_test"]


@pytest.fixture
def page(account_app: _App) -> Page:
    return account_app.page
