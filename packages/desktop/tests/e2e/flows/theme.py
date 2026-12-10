"""Choosing a theme and checking which one is shown."""

from __future__ import annotations

from typing import TYPE_CHECKING

from tests.e2e.data import load

if TYPE_CHECKING:
    from playwright.sync_api import Page

# ``--bg`` of each theme, as the browser reports it.
_BACKGROUND: dict[str, str] = load("themes")["backgrounds"]


def expect_theme(page: Page, theme: str) -> None:
    from playwright.sync_api import expect

    expect(page.locator("html")).to_have_attribute("data-theme", theme)
    expect(page.locator("body")).to_have_css("background-color", _BACKGROUND[theme])


def choose_theme(page: Page, name: str) -> None:
    page.get_by_role("button", name="Theme:").click()
    page.get_by_role("menuitemradio", name=name).click()
