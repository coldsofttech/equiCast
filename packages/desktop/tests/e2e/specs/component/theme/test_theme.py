"""Themes.

The Dark, Light and System themes on the first-run screen, before anyone signs in.
"""

from __future__ import annotations

from typing import TYPE_CHECKING, Literal

import pytest

from tests.e2e.flows.first_run import open_first_run
from tests.e2e.flows.theme import choose_theme, expect_theme

if TYPE_CHECKING:
    from playwright.sync_api import Page

pytestmark = pytest.mark.e2e


def test_dark_is_the_default_even_when_windows_is_light(page: Page) -> None:
    """Dark is the default, even when Windows is light."""
    page.emulate_media(color_scheme="light")
    open_first_run(page)

    expect_theme(page, "dark")


@pytest.mark.parametrize("name", ["Light", "Dark"])
def test_chosen_theme_applies_and_survives_a_reload(page: Page, name: str) -> None:
    """The chosen theme applies and is kept after a reload."""
    from playwright.sync_api import expect

    open_first_run(page)
    choose_theme(page, "Dark" if name == "Light" else "Light")

    choose_theme(page, name)
    expect_theme(page, name.lower())
    page.reload()

    expect_theme(page, name.lower())
    expect(page.get_by_role("button", name=f"Theme: {name}")).to_be_visible()


@pytest.mark.parametrize("scheme", ["dark", "light"])
def test_system_theme_follows_windows(page: Page, scheme: Literal["dark", "light"]) -> None:
    """The System theme matches Windows."""
    page.emulate_media(color_scheme=scheme)
    open_first_run(page)

    choose_theme(page, "System")

    expect_theme(page, scheme)


def test_system_theme_follows_a_live_change_and_survives_a_reload(page: Page) -> None:
    """The System theme updates when Windows changes."""
    from playwright.sync_api import expect

    page.emulate_media(color_scheme="dark")
    open_first_run(page)
    choose_theme(page, "System")

    page.emulate_media(color_scheme="light")
    expect_theme(page, "light")
    page.reload()

    expect_theme(page, "light")
    expect(page.get_by_role("button", name="Theme: System")).to_be_visible()
