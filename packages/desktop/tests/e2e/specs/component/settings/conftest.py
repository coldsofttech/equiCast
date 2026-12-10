"""A freshly opened Settings screen."""

from __future__ import annotations

from typing import TYPE_CHECKING

import pytest

from tests.e2e.flows.settings import open_settings

if TYPE_CHECKING:
    from playwright.sync_api import Page

    from tests.e2e.fixtures.app import _App


@pytest.fixture
def page(signed_in_app: _App) -> Page:
    page = signed_in_app.page
    open_settings(page)
    return page
