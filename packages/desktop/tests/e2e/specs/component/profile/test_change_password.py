"""Change password.

What the password card refuses.
"""

from __future__ import annotations

from typing import TYPE_CHECKING

import pytest

from tests.e2e.data import load
from tests.e2e.flows.account import PASSWORD
from tests.e2e.flows.profile import (
    expect_password_updated,
    password_card,
    revisit_profile,
    submit_password,
)
from tests.e2e.flows.validation import is_invalid

if TYPE_CHECKING:
    from playwright.sync_api import Page

    from tests.e2e.fixtures.app import _App

pytestmark = pytest.mark.e2e

_ACCOUNTS = load("accounts")
_NEW: str = _ACCOUNTS["new_password"]


def test_wrong_current_password_is_refused(page: Page) -> None:
    """A wrong current password is refused, without signing you out."""
    from playwright.sync_api import expect

    submit_password(page, _ACCOUNTS["wrong_password"], _NEW, _NEW)

    expect(password_card(page).get_by_role("alert")).to_be_visible()
    expect(page.get_by_role("heading", name="Your profile")).to_be_visible()


def test_mismatched_new_password_is_refused(page: Page) -> None:
    """A mismatched confirmation is refused."""
    from playwright.sync_api import expect

    submit_password(page, PASSWORD, _NEW, _ACCOUNTS["mismatched_password"])

    expect(password_card(page).get_by_role("alert")).to_contain_text("do not match")


def test_short_new_password_is_not_accepted(page: Page) -> None:
    """A new password under 8 characters is not accepted."""
    from playwright.sync_api import expect

    short = _ACCOUNTS["short_passwords"]["7 characters"]
    submit_password(page, PASSWORD, short, short)

    assert is_invalid(password_card(page).get_by_label("New password", exact=True))
    expect(password_card(page).get_by_role("status")).to_be_hidden()


def test_messages_clear_on_the_next_attempt(account_app: _App) -> None:
    """The error goes on the next attempt, and the success message on the next edit."""
    from playwright.sync_api import expect

    page = account_app.page
    revisit_profile(page)
    card = password_card(page)
    submit_password(page, PASSWORD, _NEW, _ACCOUNTS["mismatched_password"])
    expect(card.get_by_role("alert")).to_be_visible()

    submit_password(page, PASSWORD, _NEW, _NEW)
    expect_password_updated(page)
    expect(card.get_by_role("alert")).to_be_hidden()
    expect(card.get_by_label("Current password", exact=True)).to_have_value("")

    card.get_by_label("Current password", exact=True).fill(_NEW)

    expect(card.get_by_role("status")).to_be_hidden()
