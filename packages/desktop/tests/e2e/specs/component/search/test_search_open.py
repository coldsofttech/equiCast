"""Opening and closing search."""

from __future__ import annotations

from typing import TYPE_CHECKING

import pytest

from tests.e2e.data import load
from tests.e2e.flows.account import expect_signed_in, expect_signed_out, sign_in
from tests.e2e.flows.search import (
    SHORTCUT,
    dialog,
    dock_button,
    go_to,
    result,
    results,
    search_box,
    search_for,
)

if TYPE_CHECKING:
    from playwright.sync_api import Page

pytestmark = pytest.mark.e2e

_PAGES: list[str] = load("pages")


def _expect_open(page: Page) -> None:
    from playwright.sync_api import expect

    expect(dialog(page)).to_be_visible()
    expect(search_box(page)).to_be_focused()


@pytest.mark.parametrize("path", _PAGES)
def test_shortcut_opens_search_from_any_page(page: Page, path: str) -> None:
    """The keyboard shortcut opens search from any page."""
    go_to(page, path)

    page.keyboard.press(SHORTCUT)

    _expect_open(page)


@pytest.mark.parametrize("path", _PAGES)
def test_dock_opens_search_from_any_page(page: Page, path: str) -> None:
    """The dock button opens search from any page."""
    go_to(page, path)

    dock_button(page).click()

    _expect_open(page)


def test_shortcut_closes_open_search(page: Page) -> None:
    """Pressing the shortcut again closes search."""
    from playwright.sync_api import expect

    page.keyboard.press(SHORTCUT)
    _expect_open(page)

    page.keyboard.press(SHORTCUT)

    expect(dialog(page)).to_be_hidden()


def test_escape_closes_search_and_returns_focus(page: Page) -> None:
    """Escape closes search and puts you back where you were."""
    from playwright.sync_api import expect

    dock_button(page).click()
    _expect_open(page)

    page.keyboard.press("Escape")

    expect(dialog(page)).to_be_hidden()
    expect(dock_button(page)).to_be_focused()


def test_click_outside_closes_search(page: Page) -> None:
    """Clicking outside search closes it."""
    from playwright.sync_api import expect

    page.keyboard.press(SHORTCUT)
    _expect_open(page)

    page.mouse.click(5, 5)

    expect(dialog(page)).to_be_hidden()


def test_reopened_search_is_empty(page: Page) -> None:
    """Search starts empty when opened again."""
    from playwright.sync_api import expect

    page.keyboard.press(SHORTCUT)
    search_for(page, load("market")["stock_search"])
    expect(result(page, load("market")["stock"])).to_be_visible()
    page.keyboard.press("Escape")

    page.keyboard.press(SHORTCUT)

    expect(search_box(page)).to_have_value("")
    expect(results(page)).to_have_count(0)


def test_shortcut_does_nothing_before_sign_in(page: Page) -> None:
    """The shortcut does nothing before you sign in."""
    from playwright.sync_api import expect

    # A reload signs you out.
    page.reload()
    expect_signed_out(page)

    page.keyboard.press(SHORTCUT)

    expect(dialog(page)).to_be_hidden()
    sign_in(page)
    expect_signed_in(page)
