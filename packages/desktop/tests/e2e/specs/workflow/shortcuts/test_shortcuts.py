"""Using the keyboard shortcuts."""

from __future__ import annotations

import re
from typing import TYPE_CHECKING

import pytest

from tests.e2e.data import load
from tests.e2e.flows.search import SHORTCUT, dialog, go_to, search_box

if TYPE_CHECKING:
    from playwright.sync_api import Page

pytestmark = pytest.mark.e2e

_PAGES: list[str] = load("pages")
_TARGETS = {
    "Control+Shift+K": "/screener",
    "Control+Shift+A": "/accounts",
    "Control+Shift+H": "/dashboard",
    "F1": "/help",
}


def _expect_page(page: Page, path: str) -> None:
    from playwright.sync_api import expect

    expect(page).to_have_url(re.compile(f"#{path}$"))


@pytest.mark.parametrize("keys", _TARGETS)
@pytest.mark.parametrize("start", ["/dashboard", "/holdings/AAPL", "/settings"])
def test_page_shortcuts_work_from_other_pages(page: Page, start: str, keys: str) -> None:
    """Each page shortcut opens its page from elsewhere."""
    # Start somewhere other than the target, so that the move can be seen.
    if start == _TARGETS[keys]:
        start = "/profile"
    go_to(page, start)
    _expect_page(page, start)

    page.keyboard.press(keys)

    _expect_page(page, _TARGETS[keys])


def test_screener_shortcut_again_moves_to_the_ticker_box(page: Page) -> None:
    """On the Screener, its shortcut moves to the ticker box."""
    from playwright.sync_api import expect

    page.keyboard.press("Control+Shift+K")
    _expect_page(page, "/screener")
    box = page.locator("#screener-text")
    expect(box).to_be_visible()
    expect(box).not_to_be_focused()

    page.keyboard.press("Control+Shift+K")

    expect(box).to_be_focused()


@pytest.mark.parametrize("path", _PAGES)
def test_search_shortcut_opens_and_closes_on_every_page(page: Page, path: str) -> None:
    """Search opens and closes with its shortcut on every page, leaving you there."""
    from playwright.sync_api import expect

    go_to(page, path)
    page.keyboard.press(SHORTCUT)
    expect(search_box(page)).to_be_focused()

    page.keyboard.press(SHORTCUT)

    expect(dialog(page)).to_be_hidden()
    _expect_page(page, path)


def test_escape_closes_the_create_account_dialog(page: Page) -> None:
    """Esc closes a dialog such as Create account."""
    from playwright.sync_api import expect

    go_to(page, "/accounts")
    page.get_by_role("button", name="Create account").click()
    form = page.get_by_role("dialog", name="Create account")
    expect(form).to_be_visible()

    page.keyboard.press("Escape")

    expect(form).to_be_hidden()
