"""The signed-in app that search tests share, back on the dashboard."""

from __future__ import annotations

from typing import TYPE_CHECKING

import pytest

from tests.e2e.flows.search import dialog, go_to

if TYPE_CHECKING:
    from playwright.sync_api import Page

    from tests.e2e.fixtures.app import _App


@pytest.fixture
def page(search_app: _App) -> Page:
    from playwright.sync_api import expect

    page = search_app.page
    page.keyboard.press("Escape")
    expect(dialog(page)).to_be_hidden()
    go_to(page, "/dashboard")
    return page
