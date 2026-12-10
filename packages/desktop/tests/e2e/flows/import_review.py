"""Reading and changing the "Review your import" screen."""

from __future__ import annotations

import re
from typing import TYPE_CHECKING

from tests.e2e.data import load
from tests.e2e.fixtures.throttle import wait_for_turn
from tests.e2e.flows.importing import choose_file, expect_review

if TYPE_CHECKING:
    from playwright.sync_api import Locator, Page

IMPORTS = load("imports")


def review(page: Page, content: str, source: str = "Generic") -> None:
    """Pick a file and wait for its review, without importing it."""
    choose_file(page, content, source)
    expect_review(page)


def section_button(page: Page, title: str) -> Locator:
    return page.get_by_role("button", name=re.compile(rf"^{title} \d+"))


def section(page: Page, title: str) -> Locator:
    return page.get_by_role("region", name=re.compile(rf"^{title}"))


def tick(page: Page, ticker: str) -> Locator:
    return page.get_by_role("checkbox", name=f"Import {ticker}", exact=True)


def expect_tickers(page: Page, tickers: list[str]) -> None:
    """The positions listed, in this order."""
    from playwright.sync_api import expect

    boxes = page.locator("input[type='checkbox'][aria-label^='Import ']")
    expect(boxes).to_have_count(len(tickers))
    for index, ticker in enumerate(tickers):
        expect(boxes.nth(index)).to_have_attribute("aria-label", f"Import {ticker}")


def commit_button(page: Page) -> Locator:
    return page.get_by_role("button", name=re.compile(r"^Import \d+"))


def symbol_box(page: Page, ticker: str) -> Locator:
    return page.get_by_label(f"Symbol for {ticker}", exact=True)


def set_symbol(page: Page, ticker: str, symbol: str) -> None:
    """Type another symbol for a file ticker; the review is worked out again, live."""
    wait_for_turn(2.0)
    symbol_box(page, ticker).fill(symbol)
