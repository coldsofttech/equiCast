"""Search results.

These searches are live. They check that an expected result is there, not the whole list.
"""

from __future__ import annotations

import re
from typing import TYPE_CHECKING

import pytest

from tests.e2e.data import load
from tests.e2e.fixtures.pause import pause_after_test
from tests.e2e.flows.search import (
    SHORTCUT,
    dialog,
    result,
    results,
    search_box,
    search_for,
)

if TYPE_CHECKING:
    from playwright.sync_api import Page, Request

_MARKET = load("market")
_BLANK: dict[str, str] = _MARKET["blank_searches"]

__all__ = ["pause_after_test"]

pytestmark = [pytest.mark.e2e, pytest.mark.usefixtures("pause_after_test")]


@pytest.mark.parametrize(("symbol", "label"), _MARKET["type_labels"])
def test_result_shows_its_type(page: Page, symbol: str, label: str) -> None:
    """Each type of instrument is shown with its label."""
    from playwright.sync_api import expect

    page.keyboard.press(SHORTCUT)

    search_for(page, symbol)

    expect(result(page, symbol).locator(".type-badge")).to_have_text(label)


def test_search_by_name(page: Page) -> None:
    """Searching by name finds the matching instrument."""
    from playwright.sync_api import expect

    page.keyboard.press(SHORTCUT)

    search_for(page, _MARKET["name_search"])

    expect(result(page, _MARKET["name_search_finds"])).to_be_visible()


@pytest.mark.parametrize("text", list(_BLANK.values()), ids=list(_BLANK))
def test_blank_search_does_nothing(page: Page, text: str) -> None:
    """An empty search does nothing."""
    from playwright.sync_api import expect

    sent: list[str] = []

    def record(request: Request) -> None:
        if "/market/search" in request.url:
            sent.append(request.url)

    page.on("request", record)
    page.keyboard.press(SHORTCUT)

    search_for(page, text)

    expect(results(page)).to_have_count(0)
    # A real search afterwards is then the only one sent.
    search_for(page, _MARKET["stock"])
    page.remove_listener("request", record)
    assert len(sent) == 1


def test_no_matches_offers_a_ticker_request(page: Page) -> None:
    """With no matches, you can request the ticker."""
    from playwright.sync_api import expect

    page.keyboard.press(SHORTCUT)

    search_for(page, _MARKET["no_match"])

    expect(dialog(page).get_by_text("No matches found.")).to_be_visible()
    link = dialog(page).get_by_role("link", name="Request this ticker on GitHub")
    expect(link).to_have_attribute("href", re.compile(r"^https://github\.com/"))


def test_arrow_keys_move_through_results(page: Page) -> None:
    """The arrow keys move between the box and the results."""
    from playwright.sync_api import expect

    page.keyboard.press(SHORTCUT)
    search_for(page, _MARKET["name_search"])
    expect(results(page).nth(1)).to_be_visible()

    page.keyboard.press("ArrowDown")
    expect(results(page).nth(0)).to_be_focused()
    page.keyboard.press("ArrowDown")
    expect(results(page).nth(1)).to_be_focused()
    page.keyboard.press("ArrowUp")
    page.keyboard.press("ArrowUp")
    expect(search_box(page)).to_be_focused()
