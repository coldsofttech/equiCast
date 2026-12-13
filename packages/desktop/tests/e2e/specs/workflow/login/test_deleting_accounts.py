"""Login workflow: deleting accounts."""

from __future__ import annotations

from typing import TYPE_CHECKING

import pytest

from tests.e2e.data import load
from tests.e2e.flows.account import (
    PASSWORD,
    USERNAME,
    expect_signed_in,
    expect_signed_out,
    fill_credentials,
    log_out,
    sign_in,
    tiles,
)
from tests.e2e.flows.profile import ask_to_delete, confirm_delete, delete_card

if TYPE_CHECKING:
    from tests.e2e.fixtures.app import _App

pytestmark = pytest.mark.e2e

_ACCOUNTS = load("accounts")
_FIRST_PASSWORD: str = _ACCOUNTS["new_password"]
_SECOND: str = _ACCOUNTS["second_username"]
_THIRD: str = _ACCOUNTS["third_username"]


def test_cancelling_keeps_the_account(app: _App) -> None:
    """Cancelling a deletion keeps the account."""
    from playwright.sync_api import expect

    sign_in(app.page, _THIRD)
    ask_to_delete(app.page, PASSWORD)

    delete_card(app.page).get_by_role("button", name="Cancel").click()

    expect(delete_card(app.page).get_by_role("button", name="Delete account")).to_be_visible()
    log_out(app.page)
    sign_in(app.page, _THIRD)
    expect_signed_in(app.page)


def test_wrong_password_keeps_the_account(app: _App) -> None:
    """A wrong password does not delete the account."""
    from playwright.sync_api import expect

    ask_to_delete(app.page, _ACCOUNTS["wrong_password"])
    confirm_delete(app.page)

    expect(delete_card(app.page).get_by_role("alert")).to_be_visible()


def test_deleting_one_account_keeps_the_others(app: _App) -> None:
    """Deleting one of three accounts brings the tiles back, and the others still work."""
    from playwright.sync_api import expect

    delete_card(app.page).get_by_label("Enter your password to confirm").first.fill(PASSWORD)
    confirm_delete(app.page)

    expect_signed_out(app.page)
    expect(tiles(app.page)).to_have_count(2)
    sign_in(app.page, _SECOND)
    expect_signed_in(app.page)


def test_deleting_every_account_returns_to_the_first_screen(app: _App) -> None:
    """Deleting the last account returns to the first screen."""
    from playwright.sync_api import expect

    ask_to_delete(app.page, PASSWORD)
    confirm_delete(app.page)
    sign_in(app.page, USERNAME, _FIRST_PASSWORD)
    ask_to_delete(app.page, _FIRST_PASSWORD)
    confirm_delete(app.page)

    expect(app.page.get_by_role("heading", name="Create your account")).to_be_visible()


def test_a_deleted_username_can_be_used_again(app: _App) -> None:
    """A deleted username can be used again."""
    from playwright.sync_api import expect

    fill_credentials(app.page)

    heading = app.page.get_by_role("heading", name="Set your security questions")
    expect(heading).to_be_visible()
