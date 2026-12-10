"""Login workflow: first screen checks.

What the screen shown before any user exists refuses, so it runs before any account is
created. Nothing here creates an account.
"""

from __future__ import annotations

from typing import TYPE_CHECKING

import pytest

from tests.e2e.data import load
from tests.e2e.flows.account import PASSWORD, fill_credentials, password_field, question
from tests.e2e.flows.validation import is_invalid

if TYPE_CHECKING:
    from playwright.sync_api import Page

    from tests.e2e.fixtures.app import _App

_ACCOUNTS = load("accounts")
_SHORT: dict[str, str] = _ACCOUNTS["short_passwords"]

pytestmark = pytest.mark.e2e


def _expect_first_step(page: Page) -> None:
    from playwright.sync_api import expect

    expect(question(page, 1)).to_be_hidden()
    expect(page.get_by_role("button", name="Continue")).to_be_visible()


def test_username_is_required(app: _App) -> None:
    """An empty username is not accepted."""
    fill_credentials(app.page, username="")

    assert is_invalid(app.page.get_by_label("Username"))
    _expect_first_step(app.page)


@pytest.mark.parametrize("password", list(_SHORT.values()), ids=list(_SHORT))
def test_short_password_is_not_accepted(app: _App, password: str) -> None:
    """A password under 8 characters is not accepted."""
    fill_credentials(app.page, password="")
    # Typed key by key: the browser only checks the length of what a person types.
    password_field(app.page).press_sequentially(password)
    app.page.get_by_role("button", name="Continue").click()

    assert is_invalid(password_field(app.page))
    _expect_first_step(app.page)


def test_blank_username_shows_an_error(app: _App) -> None:
    """A username of only spaces shows an error and creates nothing."""
    from playwright.sync_api import expect

    fill_credentials(app.page, username=_ACCOUNTS["blank_username"], password=PASSWORD)

    expect(app.page.get_by_role("alert")).to_contain_text("username must not be empty")
    app.page.reload()
    expect(app.page.get_by_role("heading", name="Create your account")).to_be_visible()
