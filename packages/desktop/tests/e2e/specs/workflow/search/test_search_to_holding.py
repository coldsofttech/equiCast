"""Finding a holding and opening its page.

Searches and holding pages are live.
"""

from __future__ import annotations

from typing import TYPE_CHECKING
from urllib.parse import unquote

import pytest

from tests.e2e.data import load
from tests.e2e.fixtures.pause import pause_after_test
from tests.e2e.flows.search import (
    LIVE_TIMEOUT,
    SHORTCUT,
    dialog,
    dock_button,
    result,
    results,
    search_for,
    skip_if_unavailable,
)

if TYPE_CHECKING:
    from playwright.sync_api import Page

_MARKET = load("market")

__all__ = ["pause_after_test"]

pytestmark = [pytest.mark.e2e, pytest.mark.usefixtures("pause_after_test")]


def _expect_holding(page: Page, symbol: str) -> None:
    from playwright.sync_api import expect

    expect(dialog(page)).to_be_hidden()
    shown = page.locator(".holding-heading").get_by_text(symbol, exact=True)
    expect(shown.or_(page.get_by_role("alert"))).to_be_visible(timeout=LIVE_TIMEOUT)
    skip_if_unavailable(page)
    expect(shown).to_be_visible()
    assert unquote(page.url).endswith(f"#/holdings/{symbol}")


def test_selecting_a_result_opens_the_holding(page: Page) -> None:
    """Selecting a result opens that holding's page."""
    dock_button(page).click()
    search_for(page, _MARKET["stock_search"])

    result(page, _MARKET["stock"]).click()

    _expect_holding(page, _MARKET["stock"])


def test_holding_can_be_opened_with_the_keyboard_only(page: Page) -> None:
    """A holding can be found and opened with the keyboard only."""
    from playwright.sync_api import expect

    page.keyboard.press(SHORTCUT)
    page.keyboard.type(_MARKET["etf"])
    page.keyboard.press("Enter")
    expect(results(page).first).to_be_visible(timeout=LIVE_TIMEOUT)

    page.keyboard.press("ArrowDown")
    page.keyboard.press("Enter")

    _expect_holding(page, _MARKET["etf"])


@pytest.mark.parametrize("symbol", _MARKET["special_symbols"])
def test_symbols_with_special_characters(page: Page, symbol: str) -> None:
    """Symbols with special characters open the right page."""
    page.keyboard.press(SHORTCUT)
    search_for(page, symbol)

    result(page, symbol).click()

    _expect_holding(page, symbol)


def test_search_from_a_holding_and_go_back(page: Page) -> None:
    """You can search from one holding to another, and go back."""
    page.keyboard.press(SHORTCUT)
    search_for(page, _MARKET["stock"])
    result(page, _MARKET["stock"]).click()
    _expect_holding(page, _MARKET["stock"])

    page.keyboard.press(SHORTCUT)
    search_for(page, _MARKET["etf"])
    result(page, _MARKET["etf"]).click()
    _expect_holding(page, _MARKET["etf"])

    page.go_back()

    _expect_holding(page, _MARKET["stock"])
