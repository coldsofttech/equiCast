"""One account's changes leave another alone."""

from __future__ import annotations

from typing import TYPE_CHECKING

import pytest

from tests.e2e.data import load
from tests.e2e.flows.account import (
    ANSWERS,
    USERNAME,
    add_account,
    log_out,
    sign_in,
    tiles,
)
from tests.e2e.flows.photo import choose_photo, initials
from tests.e2e.flows.profile import (
    expect_details_saved,
    expect_in_app,
    expect_password_updated,
    expect_questions_saved,
    open_profile,
    save_details,
    save_questions,
    submit_password,
)
from tests.e2e.flows.recovery import verify_answers

if TYPE_CHECKING:
    from tests.e2e.fixtures.app import _App

pytestmark = pytest.mark.e2e

_ACCOUNTS = load("accounts")
_SECOND: str = _ACCOUNTS["second_username"]
_NEW_PASSWORD: str = _ACCOUNTS["new_password"]


def test_changes_stay_with_their_own_account(account_app: _App) -> None:
    """Changing one account's name, photo, password and answers leaves the other as it was."""
    from playwright.sync_api import expect

    page = account_app.page
    log_out(page)
    add_account(page, _SECOND)
    open_profile(page)
    page.get_by_label("First name").fill(_ACCOUNTS["first_name"])
    choose_photo(page)
    save_details(page)
    expect_details_saved(page)
    submit_password(page, _ACCOUNTS["password"], _NEW_PASSWORD, _NEW_PASSWORD)
    expect_password_updated(page)
    save_questions(page, tuple(_ACCOUNTS["new_answers"]))
    expect_questions_saved(page)
    log_out(page)

    first = tiles(page).filter(has_text=USERNAME)
    expect(first.locator(".login-avatar-photo")).to_have_count(0)
    sign_in(page)
    expect_in_app(page)
    open_profile(page)
    expect(page.get_by_label("First name")).to_have_value("")
    expect(initials(page)).to_be_visible()
    log_out(page)
    tiles(page).filter(has_text=USERNAME).click()
    page.get_by_role("button", name="Forgot password?").click()
    verify_answers(page, ANSWERS)

    expect(page.get_by_label("New password", exact=True)).to_be_visible()
