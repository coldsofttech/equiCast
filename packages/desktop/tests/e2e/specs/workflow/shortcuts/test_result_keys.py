"""Choosing a search result with the keyboard. The search is live."""

from __future__ import annotations

import re
from typing import TYPE_CHECKING

import pytest

from tests.e2e.data import load
from tests.e2e.fixtures.pause import pause_after_test
from tests.e2e.flows.search import SHORTCUT, dialog, results, search_box, search_for

if TYPE_CHECKING:
    from playwright.sync_api import Page

__all__ = ["pause_after_test"]

pytestmark = [pytest.mark.e2e, pytest.mark.usefixtures("pause_after_test")]


def test_arrows_choose_a_result_and_enter_opens_it(page: Page) -> None:
    """The arrow keys move down and back up, and Enter opens the chosen result."""
    from playwright.sync_api import expect

    page.keyboard.press(SHORTCUT)
    search_for(page, load("market")["name_search"])
    search_box(page).focus()
    page.keyboard.press("ArrowDown")
    expect(results(page).nth(0)).to_be_focused()
    page.keyboard.press("ArrowDown")
    expect(results(page).nth(1)).to_be_focused()
    page.keyboard.press("ArrowUp")
    expect(results(page).nth(0)).to_be_focused()
    page.keyboard.press("ArrowUp")
    expect(search_box(page)).to_be_focused()

    page.keyboard.press("ArrowDown")
    page.keyboard.press("Enter")

    expect(dialog(page)).to_be_hidden()
    expect(page).to_have_url(re.compile(r"#/holdings/.+"))
