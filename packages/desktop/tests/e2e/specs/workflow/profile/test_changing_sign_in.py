"""Changing your password and security questions."""

from __future__ import annotations

from typing import TYPE_CHECKING

import pytest

from tests.e2e.data import load
from tests.e2e.flows.account import ANSWERS, PASSWORD, USERNAME, log_out, sign_in, tiles
from tests.e2e.flows.profile import (
    expect_in_app,
    expect_password_updated,
    expect_questions_saved,
    open_profile,
    save_questions,
    submit_password,
)
from tests.e2e.flows.recovery import reset_password, verify_answers

if TYPE_CHECKING:
    from tests.e2e.fixtures.app import _App

pytestmark = pytest.mark.e2e

_ACCOUNTS = load("accounts")
_NEW_PASSWORD: str = _ACCOUNTS["new_password"]
_NEW_ANSWERS = tuple(_ACCOUNTS["new_answers"])


def test_changed_password_replaces_the_old(account_app: _App) -> None:
    """After a change you stay signed in, and only the new password signs in."""
    from playwright.sync_api import expect

    page = account_app.page
    open_profile(page)
    submit_password(page, PASSWORD, _NEW_PASSWORD, _NEW_PASSWORD)
    expect_password_updated(page)
    expect_in_app(page)
    log_out(page)

    sign_in(page, USERNAME, PASSWORD)
    expect(page.get_by_role("alert")).to_be_visible()
    page.reload()
    sign_in(page, USERNAME, _NEW_PASSWORD)

    expect_in_app(page)


def test_changed_answers_replace_the_old(account_app: _App) -> None:
    """After a change, only the new answers reset a forgotten password."""
    from playwright.sync_api import expect

    page = account_app.page
    open_profile(page)
    save_questions(page, _NEW_ANSWERS)
    expect_questions_saved(page)
    log_out(page)
    tiles(page).filter(has_text=USERNAME).click()
    page.get_by_role("button", name="Forgot password?").click()

    verify_answers(page, ANSWERS)
    expect(page.get_by_role("alert")).to_be_visible()
    verify_answers(page, _NEW_ANSWERS)
    reset_password(page, _NEW_PASSWORD, _NEW_PASSWORD)

    expect(page.get_by_role("status")).to_contain_text("Password updated")
