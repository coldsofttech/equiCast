"""Showing and hiding a password, wherever one is typed."""

from __future__ import annotations

from typing import TYPE_CHECKING

import pytest

from tests.e2e.flows.account import (
    PASSWORD,
    USERNAME,
    expect_signed_out,
    password_field,
    sign_in,
    tiles,
)
from tests.e2e.flows.search import go_to

if TYPE_CHECKING:
    from playwright.sync_api import Locator, Page

pytestmark = pytest.mark.e2e

# Where a password is typed, and which of the screen's password fields it is.
_FIELDS = {"sign in": 0, "current": 0, "new": 1, "confirm": 2, "delete": 0}
_INPUTS = ".login-field:has(button.login-reveal) input"


def _open(page: Page, where: str) -> Locator:
    """Show the field afresh. A reload signs you out, so nothing is carried over."""
    from playwright.sync_api import expect

    page.reload()
    expect_signed_out(page)
    if where == "sign in":
        tiles(page).filter(has_text=USERNAME).click()
        return password_field(page)
    sign_in(page)
    expect(page.get_by_role("heading", name="Dashboard")).to_be_visible()
    go_to(page, "/profile")
    if where == "delete":
        page.get_by_role("button", name="Delete account").click()
        return page.locator("#profile-delete-password")
    return page.locator(_INPUTS).nth(_FIELDS[where])


def _eye(field: Locator) -> Locator:
    return field.locator("xpath=..").locator("button.login-reveal")


def _expect_masked(field: Locator, masked: bool = True) -> None:
    from playwright.sync_api import expect

    expect(field).to_have_attribute("type", "password" if masked else "text")
    name = "Show password" if masked else "Hide password"
    expect(_eye(field)).to_have_accessible_name(name)


@pytest.mark.parametrize("where", _FIELDS)
def test_password_is_hidden_by_default(page: Page, where: str) -> None:
    """A password field starts masked."""
    _expect_masked(_open(page, where))


@pytest.mark.parametrize("where", _FIELDS)
def test_eye_shows_and_hides_the_password(page: Page, where: str) -> None:
    """The eye shows the password and hides it again, keeping what was typed."""
    from playwright.sync_api import expect

    field = _open(page, where)
    field.fill(PASSWORD)
    url = page.url

    _eye(field).click()
    _expect_masked(field, masked=False)
    _eye(field).click()
    _expect_masked(field)

    expect(field).to_have_value(PASSWORD)
    expect(page.get_by_role("alert")).to_have_count(0)
    assert page.url == url


def test_each_field_is_shown_on_its_own(page: Page) -> None:
    """Showing one password leaves the others masked."""
    field = _open(page, "new")
    inputs = page.locator(_INPUTS)

    _eye(field).click()

    _expect_masked(field, masked=False)
    _expect_masked(inputs.nth(_FIELDS["current"]))
    _expect_masked(inputs.nth(_FIELDS["confirm"]))


@pytest.mark.parametrize("where", _FIELDS)
def test_eye_works_with_the_keyboard(page: Page, where: str) -> None:
    """The eye can be reached and pressed without a mouse."""
    from playwright.sync_api import expect

    field = _open(page, where)
    field.focus()

    page.keyboard.press("Tab")
    expect(_eye(field)).to_be_focused()
    page.keyboard.press("Enter")
    _expect_masked(field, masked=False)
    page.keyboard.press("Space")
    _expect_masked(field)


@pytest.mark.parametrize("where", _FIELDS)
def test_password_is_hidden_again_after_leaving(page: Page, where: str) -> None:
    """A shown password is masked again when you come back."""
    _eye(_open(page, where)).click()

    _expect_masked(_open(page, where))
