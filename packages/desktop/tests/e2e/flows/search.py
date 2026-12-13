"""Opening the search and using it. Searches are live, so they are given time to answer."""

from __future__ import annotations

import re
from typing import TYPE_CHECKING

import pytest

from tests.e2e.fixtures.throttle import wait_for_turn

if TYPE_CHECKING:
    from playwright.sync_api import Locator, Page

SHORTCUT = "Control+k"
# How long a live call may take, in milliseconds.
LIVE_TIMEOUT = 30_000
# Screens that value holdings answer slowly when several workers are calling Yahoo at once.
SLOW_TIMEOUT = 90_000
# The least time between two searches, in seconds, so that Yahoo is not asked in bursts.
_PAUSE = 2.0


def dialog(page: Page) -> Locator:
    return page.get_by_role("dialog", name="Search tickers")


def search_box(page: Page) -> Locator:
    return dialog(page).get_by_role("searchbox")


def dock_button(page: Page) -> Locator:
    return page.get_by_role("button", name="Search tickers")


def results(page: Page) -> Locator:
    return dialog(page).get_by_role("list", name="Search results").get_by_role("button")


def result(page: Page, symbol: str) -> Locator:
    """The result with exactly this symbol; a search returns related ones too."""
    exact = page.locator("strong", has_text=re.compile(rf"^{re.escape(symbol)}$"))
    return results(page).filter(has=exact)


def skip_if_unavailable(page: Page) -> None:
    """Skip the test when the app says Yahoo failed: a limit and an outage look the same."""
    failure = page.get_by_role("alert").filter(has_text="Yahoo Finance")
    if failure.is_visible():
        pytest.skip(f"{failure.inner_text()} (it may be limiting requests)")


def search_for(page: Page, text: str) -> None:
    """Type into the open search, press Enter and wait for the answer."""
    from playwright.sync_api import expect

    search_box(page).fill(text)
    if text.strip():
        wait_for_turn(_PAUSE)
    search_box(page).press("Enter")
    if not text.strip():
        return
    box = dialog(page)
    answer = results(page).first.or_(box.get_by_text("No matches found."))
    expect(answer.or_(box.get_by_role("alert"))).to_be_visible(timeout=LIVE_TIMEOUT)
    expect(box.get_by_role("status")).to_be_hidden(timeout=LIVE_TIMEOUT)
    skip_if_unavailable(page)


def go_to(page: Page, path: str) -> None:
    """Move to another page of the app without reloading, which would sign you out."""
    page.evaluate("path => { window.location.hash = path; }", path)
