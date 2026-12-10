"""Measuring where things sit, at the screen sizes the app is checked at."""

from __future__ import annotations

from contextlib import contextmanager
from typing import TYPE_CHECKING

from tests.e2e.flows.first_run import SCREENS

if TYPE_CHECKING:
    from collections.abc import Iterator

    from playwright.sync_api import FloatRect, Locator, Page


@contextmanager
def at_screen(page: Page, screen: str) -> Iterator[None]:
    """Size the page to one of ``SCREENS``, and put its own size back afterwards."""
    original = page.viewport_size
    width, height = SCREENS[screen]
    page.set_viewport_size({"width": width, "height": height})
    try:
        yield
    finally:
        if original:
            page.set_viewport_size(original)


def box(locator: Locator) -> FloatRect:
    """The position and size of something that is shown."""
    found = locator.bounding_box()
    assert found is not None, f"{locator} is not shown"
    return found
