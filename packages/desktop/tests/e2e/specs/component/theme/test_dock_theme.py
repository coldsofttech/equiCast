"""Themes after login.

The Dark, Light and System themes, chosen from the dock. These tests have their own app, so the
account they create is not seen by the before-login tests.
"""

from __future__ import annotations

from typing import TYPE_CHECKING, Literal

import pytest

from tests.e2e.fixtures.signed_in import signed_in_app
from tests.e2e.flows.account import expect_signed_in, sign_in
from tests.e2e.flows.theme import choose_theme, expect_theme

if TYPE_CHECKING:
    from playwright.sync_api import Locator, Page

    from tests.e2e.fixtures.app import _App

__all__ = ["signed_in_app"]

pytestmark = pytest.mark.e2e


@pytest.fixture
def page(signed_in_app: _App) -> Page:
    """Signed in, with no theme chosen yet and Windows set to dark."""
    signed_in_app.page.emulate_media(color_scheme="dark")
    signed_in_app.page.evaluate("localStorage.clear()")
    _reload_and_sign_in(signed_in_app.page)
    return signed_in_app.page


def _reload_and_sign_in(page: Page) -> None:
    # A reload signs you out.
    page.reload()
    sign_in(page)
    expect_signed_in(page)


def _dock_button(page: Page, theme: str) -> Locator:
    dock = page.get_by_role("navigation", name="equiCast")
    return dock.get_by_role("button", name=f"Theme: {theme}")


def test_dark_is_the_default_in_the_dock(page: Page) -> None:
    """Dark is the default after login, even when Windows is light."""
    from playwright.sync_api import expect

    page.emulate_media(color_scheme="light")

    expect_theme(page, "dark")
    expect(_dock_button(page, "Dark")).to_be_visible()


@pytest.mark.parametrize("name", ["Light", "Dark"])
def test_theme_chosen_in_the_dock_applies_and_is_kept(page: Page, name: str) -> None:
    """A theme chosen in the dock applies and is kept after signing in again."""
    from playwright.sync_api import expect

    choose_theme(page, "Dark" if name == "Light" else "Light")

    choose_theme(page, name)
    expect_theme(page, name.lower())
    _reload_and_sign_in(page)

    expect_theme(page, name.lower())
    expect(_dock_button(page, name)).to_be_visible()


@pytest.mark.parametrize("scheme", ["dark", "light"])
def test_system_theme_in_the_dock_follows_windows(
    page: Page, scheme: Literal["dark", "light"]
) -> None:
    """The System theme chosen in the dock matches Windows."""
    page.emulate_media(color_scheme=scheme)

    choose_theme(page, "System")

    expect_theme(page, scheme)


def test_system_theme_in_the_dock_follows_a_live_change(page: Page) -> None:
    """The System theme updates when Windows changes, and is kept after signing in again."""
    from playwright.sync_api import expect

    choose_theme(page, "System")

    page.emulate_media(color_scheme="light")
    expect_theme(page, "light")
    _reload_and_sign_in(page)

    expect_theme(page, "light")
    expect(_dock_button(page, "System")).to_be_visible()
