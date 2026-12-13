"""The screen shown before any user exists."""

from __future__ import annotations

from typing import TYPE_CHECKING

from tests.e2e.data import load

if TYPE_CHECKING:
    from playwright.sync_api import Page

# The size the app's window opens at, and a maximised full HD screen.
SCREENS: dict[str, tuple[int, int]] = {k: (w, h) for k, (w, h) in load("screens").items()}


def open_first_run(page: Page, screen: str = "small") -> None:
    """Show the "Create your account" screen at one of ``SCREENS``."""
    from playwright.sync_api import expect

    width, height = SCREENS[screen]
    page.set_viewport_size({"width": width, "height": height})
    page.goto("/")
    expect(page.get_by_role("heading", name="Create your account")).to_be_visible()
