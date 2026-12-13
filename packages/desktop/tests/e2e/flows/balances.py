"""Hiding balances and checking what is masked."""

from __future__ import annotations

import re
from typing import TYPE_CHECKING

from tests.e2e.flows.search import LIVE_TIMEOUT

if TYPE_CHECKING:
    from playwright.sync_api import Locator, Page

_MASK = "••••"
# Large figures show the currency's code instead of its symbol.
_MONEY = re.compile(r"(?:[£$€₹]|GBP|USD|EUR|INR)\s?\d")


def hide_button(page: Page) -> Locator:
    return page.get_by_role("button", name="Hide balances")


def show_button(page: Page) -> Locator:
    return page.get_by_role("button", name="Show balances")


def ensure_shown(page: Page) -> None:
    if show_button(page).count():
        show_button(page).click()


def expect_money(*areas: Locator) -> None:
    from playwright.sync_api import expect

    for area in areas:
        expect(area).to_contain_text(_MONEY, timeout=LIVE_TIMEOUT)
        expect(area).not_to_contain_text(_MASK)


def expect_masked(*areas: Locator) -> None:
    from playwright.sync_api import expect

    for area in areas:
        expect(area).to_contain_text(_MASK)
        expect(area).not_to_contain_text(_MONEY)


def check_hide_and_restore(page: Page, *areas: Locator) -> None:
    """The areas show money, are masked when hidden, and show it again."""
    expect_money(*areas)
    hide_button(page).click()
    expect_masked(*areas)
    show_button(page).click()
    expect_money(*areas)
