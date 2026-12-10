"""What the Help page shows."""

from __future__ import annotations

from typing import TYPE_CHECKING

import pytest

from tests.e2e.data import load
from tests.e2e.flows.search import go_to
from tests.e2e.flows.theme import choose_theme, expect_theme

if TYPE_CHECKING:
    from playwright.sync_api import Page

pytestmark = pytest.mark.e2e

_ROWS: list[list[str]] = load("help")
_BOTTOM = "() => window.scrollTo(0, document.documentElement.scrollHeight)"


@pytest.mark.parametrize("way", ["menu", "key"])
def test_help_opens_from_the_menu_and_with_f1(page: Page, way: str) -> None:
    """Help opens from the account menu and with F1."""
    from playwright.sync_api import expect

    go_to(page, "/dashboard")
    expect(page.get_by_role("heading", name="Dashboard")).to_be_visible()

    if way == "key":
        page.keyboard.press("F1")
    else:
        page.get_by_role("button", name="Account menu").click()
        page.locator(".account-item").filter(has_text="Help").click()

    expect(page.get_by_role("heading", name="Help", level=1)).to_be_visible()


def test_headings_and_columns_are_shown(page: Page) -> None:
    """The page has its headings, introduction and column titles."""
    from playwright.sync_api import expect

    expect(page.get_by_role("heading", name="Help", level=1)).to_be_visible()
    expect(page.get_by_text("Ways to get around equiCast faster.")).to_be_visible()
    expect(page.get_by_role("heading", name="Keyboard shortcuts")).to_be_visible()
    expect(page.get_by_role("columnheader")).to_have_text(["Shortcut", "What it does"])


def test_every_shortcut_is_listed_in_order(page: Page) -> None:
    """Each shortcut is listed in order with its keys, name and description."""
    from playwright.sync_api import expect

    rows = page.locator(".help-table tbody tr")

    expect(rows).to_have_count(len(_ROWS))
    for index, (keys, action, detail) in enumerate(_ROWS):
        row = rows.nth(index)
        expect(row.locator(".help-keys")).to_have_text(keys)
        expect(row.locator("strong")).to_have_text(action)
        expect(row.locator(".help-detail")).to_have_text(detail)


def test_a_small_header_appears_while_scrolled(page: Page) -> None:
    """A small Help bar appears when you scroll down and goes when you scroll back."""
    from playwright.sync_api import expect

    header = page.locator(".help-compact")
    expect(header).to_be_hidden()

    page.evaluate(_BOTTOM)
    expect(header).to_have_text("Help")

    page.evaluate("() => window.scrollTo(0, 0)")
    expect(header).to_be_hidden()


def test_the_dock_does_not_hide_the_last_row(page: Page) -> None:
    """Scrolled to the bottom, the last row is clear of the dock."""
    from playwright.sync_api import expect

    page.evaluate(_BOTTOM)
    last = page.locator(".help-table tbody tr").last
    expect(last).to_be_in_viewport()

    row = last.bounding_box()
    dock = page.get_by_role("navigation", name="equiCast").bounding_box()
    assert row
    assert dock
    assert row["y"] + row["height"] <= dock["y"]


@pytest.mark.parametrize(
    ("theme", "size"), [("Light", (1280, 720)), ("Dark", (1280, 720)), ("Dark", (640, 720))]
)
def test_layout_fits_in_each_theme(page: Page, theme: str, size: tuple[int, int]) -> None:
    """The page fits the window, in light, dark and a narrow window."""
    from playwright.sync_api import expect

    page.set_viewport_size({"width": size[0], "height": size[1]})
    choose_theme(page, theme)
    expect_theme(page, theme.lower())

    expect(page.get_by_role("table")).to_be_visible()
    assert page.evaluate(
        "() => document.documentElement.scrollWidth <= document.documentElement.clientWidth"
    )
