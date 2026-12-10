"""A Help page, scrolled to the top, at the window's opening size."""

from __future__ import annotations

from typing import TYPE_CHECKING

import pytest

from tests.e2e.flows.search import go_to

if TYPE_CHECKING:
    from playwright.sync_api import Page

    from tests.e2e.fixtures.app import _App


@pytest.fixture
def page(signed_in_app: _App) -> Page:
    from playwright.sync_api import expect

    page = signed_in_app.page
    page.set_viewport_size({"width": 1280, "height": 720})
    go_to(page, "/dashboard")
    expect(page.get_by_role("heading", name="Dashboard")).to_be_visible()
    go_to(page, "/help")
    expect(page.get_by_role("table")).to_be_visible()
    page.evaluate("() => window.scrollTo(0, 0)")
    return page
