"""Profile details.

The name and username card.
"""

from __future__ import annotations

from typing import TYPE_CHECKING

import pytest

from tests.e2e.data import load
from tests.e2e.flows.account import USERNAME, add_account, log_out, sign_in
from tests.e2e.flows.profile import (
    details_card,
    expect_details_saved,
    expect_in_app,
    revisit_profile,
    save_details,
)
from tests.e2e.flows.validation import is_invalid

if TYPE_CHECKING:
    from playwright.sync_api import Page

    from tests.e2e.fixtures.app import _App

pytestmark = pytest.mark.e2e

_ACCOUNTS = load("accounts")
_SECOND: str = _ACCOUNTS["second_username"]


@pytest.fixture(scope="module", autouse=True)
def _second_account(signed_in_app: _App) -> None:
    """Another account, so that there is a username that is already taken."""
    page = signed_in_app.page
    log_out(page)
    add_account(page, _SECOND)
    log_out(page)
    sign_in(page)
    expect_in_app(page)


def test_current_details_are_filled_in(page: Page) -> None:
    """The current username is filled in."""
    from playwright.sync_api import expect

    expect(page.get_by_label("Username")).to_have_value(USERNAME)


def test_username_is_required(page: Page) -> None:
    """The username cannot be left empty."""
    from playwright.sync_api import expect

    page.get_by_label("Username").fill("")
    save_details(page)

    assert is_invalid(page.get_by_label("Username"))
    expect(details_card(page).get_by_role("status")).to_be_hidden()


def test_taken_username_is_refused(page: Page) -> None:
    """A username that is already taken is refused."""
    from playwright.sync_api import expect

    page.get_by_label("Username").fill(_SECOND)
    save_details(page)

    expect(details_card(page).get_by_role("alert")).to_be_visible()
    revisit_profile(page)
    expect(page.get_by_label("Username")).to_have_value(USERNAME)


def test_error_clears_on_the_next_save(page: Page) -> None:
    """An error goes away once the next save works."""
    from playwright.sync_api import expect

    page.get_by_label("Username").fill(_SECOND)
    save_details(page)
    expect(details_card(page).get_by_role("alert")).to_be_visible()

    page.get_by_label("Username").fill(USERNAME)
    save_details(page)

    expect_details_saved(page)
    expect(details_card(page).get_by_role("alert")).to_be_hidden()


def test_saved_message_clears_on_the_next_edit(page: Page) -> None:
    """The saved message goes away when a field is edited."""
    from playwright.sync_api import expect

    page.get_by_label("First name").fill(_ACCOUNTS["first_name"])
    save_details(page)
    expect_details_saved(page)

    page.get_by_label("Last name").fill(_ACCOUNTS["last_name"])

    expect(details_card(page).get_by_role("status")).to_be_hidden()
