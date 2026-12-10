"""What the Settings screen shows."""

from __future__ import annotations

from typing import TYPE_CHECKING

import pytest

from tests.e2e.flows.search import go_to
from tests.e2e.flows.settings import SETTINGS, choice, expect_values
from tests.e2e.flows.theme import choose_theme, expect_theme

if TYPE_CHECKING:
    from playwright.sync_api import Page

pytestmark = pytest.mark.e2e


def test_settings_open_from_the_account_menu(page: Page) -> None:
    """Settings opens from the account menu with both groups and the save button."""
    from playwright.sync_api import expect

    go_to(page, "/dashboard")
    page.get_by_role("button", name="Account menu").click()
    page.locator(".account-item").get_by_text("Settings", exact=True).click()

    expect(page.get_by_role("heading", name="Your settings")).to_be_visible()
    expect(page.get_by_role("group", name="General")).to_be_visible()
    expect(page.get_by_role("group", name="Market data")).to_be_visible()
    expect(page.get_by_role("button", name="Save changes")).to_be_enabled()


def test_a_new_account_has_the_default_settings(page: Page) -> None:
    """A new account starts with the default settings."""
    expect_values(page, SETTINGS["defaults"], SETTINGS["default_minutes"])


@pytest.mark.parametrize("label", SETTINGS["options"])
def test_each_list_offers_the_expected_choices(page: Page, label: str) -> None:
    """Each list offers exactly the expected choices."""
    from playwright.sync_api import expect

    expect(choice(page, label).locator("option")).to_have_text(SETTINGS["options"][label])


def test_the_provider_cannot_be_changed(page: Page) -> None:
    """With one market data provider, its list is locked."""
    from playwright.sync_api import expect

    expect(choice(page, "Provider")).to_be_disabled()


@pytest.mark.parametrize(
    ("theme", "size"), [("Light", (1280, 720)), ("Dark", (1280, 720)), ("Dark", (640, 720))]
)
def test_layout_fits_in_each_theme(page: Page, theme: str, size: tuple[int, int]) -> None:
    """The screen fits the window, in light, dark and a narrow window."""
    from playwright.sync_api import expect

    page.set_viewport_size({"width": size[0], "height": size[1]})
    choose_theme(page, theme)
    expect_theme(page, theme.lower())

    save_button = page.get_by_role("button", name="Save changes")
    save_button.scroll_into_view_if_needed()
    expect(save_button).to_be_in_viewport()
    assert page.evaluate(
        "() => document.documentElement.scrollWidth <= document.documentElement.clientWidth"
    )
