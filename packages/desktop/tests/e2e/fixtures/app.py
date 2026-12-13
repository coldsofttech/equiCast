"""One app and one browser page that a whole workflow shares, and can close and reopen."""

from __future__ import annotations

from typing import TYPE_CHECKING

from tests.e2e.fixtures.server import _run_app

if TYPE_CHECKING:
    from pathlib import Path

    from playwright.sync_api import Browser, Page


class _App:
    """The app on its own data folder. ``page`` changes each time it is opened."""

    page: Page

    def __init__(self, browser: Browser, folder: Path) -> None:
        self._browser = browser
        self._folder = folder

    def open(self) -> None:
        self._running = _run_app(self._folder)
        url = self._running.__enter__()
        self._context = self._browser.new_context()
        self.page = self._context.new_page()
        self.page.goto(url)

    def close(self) -> None:
        self._context.close()
        self._running.__exit__(None, None, None)

    def restart(self) -> None:
        """Close the app and open it again on the same data."""
        self.close()
        self.open()
