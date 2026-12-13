"""A signed-in app with one account, shared by the password field tests."""

from __future__ import annotations

from typing import TYPE_CHECKING

import pytest

if TYPE_CHECKING:
    from playwright.sync_api import Page

    from tests.e2e.fixtures.app import _App


@pytest.fixture
def page(signed_in_app: _App) -> Page:
    return signed_in_app.page
