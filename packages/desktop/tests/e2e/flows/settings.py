"""Reading, changing and saving the Settings screen."""

from __future__ import annotations

from typing import TYPE_CHECKING

from tests.e2e.data import load
from tests.e2e.flows.search import LIVE_TIMEOUT, go_to

if TYPE_CHECKING:
    from playwright.sync_api import Locator, Page

SETTINGS = load("settings")
MINUTES = "Live price refresh (minutes)"


def open_settings(page: Page) -> None:
    """Show Settings afresh, so that nothing left unsaved is carried over."""
    from playwright.sync_api import expect

    go_to(page, "/dashboard")
    expect(page.get_by_role("heading", name="Dashboard")).to_be_visible()
    go_to(page, "/settings")
    expect(page.get_by_role("heading", name="Your settings")).to_be_visible()
    # The full lists arrive after the screen does.
    expect(choice(page, "Default prices series").locator("option")).to_have_count(
        len(SETTINGS["options"]["Default prices series"]), timeout=LIVE_TIMEOUT
    )


def choice(page: Page, label: str) -> Locator:
    return page.get_by_role("combobox", name=label, exact=True)


def minutes(page: Page) -> Locator:
    return page.get_by_role("spinbutton", name=MINUTES)


def press_save(page: Page) -> None:
    page.get_by_role("button", name="Save changes").click()


def save(page: Page) -> None:
    from playwright.sync_api import expect

    press_save(page)
    expect(page.get_by_text("Saved", exact=True)).to_be_visible()


def change(page: Page, values: dict[str, str], refresh: str | None = None) -> None:
    """Open Settings, set these values and save."""
    open_settings(page)
    for label, value in values.items():
        choice(page, label).select_option(value)
    if refresh is not None:
        minutes(page).fill(refresh)
    save(page)


def expect_values(page: Page, values: dict[str, str], refresh: str) -> None:
    from playwright.sync_api import expect

    for label, value in values.items():
        expect(choice(page, label)).to_have_value(value)
    expect(minutes(page)).to_have_value(refresh)
