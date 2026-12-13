"""The dock button that hides and shows balances."""

from __future__ import annotations

from typing import TYPE_CHECKING

import pytest

from tests.e2e.data import load
from tests.e2e.flows.balances import ensure_shown, hide_button, show_button
from tests.e2e.flows.search import go_to

if TYPE_CHECKING:
    from tests.e2e.fixtures.app import _App

pytestmark = pytest.mark.e2e


def test_balances_are_shown_after_signing_in(account_app: _App) -> None:
    """Balances are shown when you first sign in."""
    from playwright.sync_api import expect

    expect(hide_button(account_app.page)).to_be_visible()


@pytest.mark.parametrize("way", ["click", "Enter", "Space"])
def test_button_switches_between_hide_and_show(signed_in_app: _App, way: str) -> None:
    """The button switches between hiding and showing, by mouse or keyboard."""
    from playwright.sync_api import expect

    page = signed_in_app.page
    ensure_shown(page)
    for button, other in ((hide_button, show_button), (show_button, hide_button)):
        if way == "click":
            button(page).click()
        else:
            button(page).press(way)
        expect(other(page)).to_be_visible()


@pytest.mark.parametrize("path", load("pages"))
def test_button_is_on_every_page(signed_in_app: _App, path: str) -> None:
    """The button is in the dock on every page."""
    from playwright.sync_api import expect

    go_to(signed_in_app.page, path)

    expect(hide_button(signed_in_app.page).or_(show_button(signed_in_app.page))).to_be_visible()
