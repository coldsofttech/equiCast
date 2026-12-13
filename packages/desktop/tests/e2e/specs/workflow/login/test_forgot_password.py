"""Login workflow: forgotten password."""

from __future__ import annotations

from typing import TYPE_CHECKING

import pytest

from tests.e2e.data import load
from tests.e2e.flows.account import (
    ANSWERS,
    PASSWORD,
    USERNAME,
    expect_signed_in,
    log_out,
    sign_in,
    tiles,
)
from tests.e2e.flows.recovery import reset_password, verify_answers

if TYPE_CHECKING:
    from tests.e2e.fixtures.app import _App

pytestmark = pytest.mark.e2e

_ACCOUNTS = load("accounts")
_NEW_PASSWORD: str = _ACCOUNTS["new_password"]


def test_wrong_answers_are_refused(app: _App) -> None:
    """Wrong security answers are refused."""
    from playwright.sync_api import expect

    tiles(app.page).filter(has_text=USERNAME).click()
    app.page.get_by_role("button", name="Forgot password?").click()

    verify_answers(app.page, tuple(_ACCOUNTS["wrong_answers"]))

    expect(app.page.get_by_role("alert")).to_be_visible()
    expect(app.page.get_by_label("New password", exact=True)).to_be_hidden()


def test_mismatched_new_password_is_refused(app: _App) -> None:
    """Right answers ask for a new password, and a mismatched confirmation is refused."""
    from playwright.sync_api import expect

    verify_answers(app.page, ANSWERS)
    reset_password(app.page, _NEW_PASSWORD, _ACCOUNTS["mismatched_password"])

    expect(app.page.get_by_role("alert")).to_contain_text("do not match")


def test_new_password_replaces_the_old(app: _App) -> None:
    """After the reset, the old password fails and the new one works."""
    from playwright.sync_api import expect

    reset_password(app.page, _NEW_PASSWORD, _NEW_PASSWORD)
    expect(app.page.get_by_role("status")).to_contain_text("Password updated")

    sign_in(app.page, USERNAME, PASSWORD)
    expect(app.page.get_by_role("alert")).to_be_visible()
    app.page.reload()
    sign_in(app.page, USERNAME, _NEW_PASSWORD)

    expect_signed_in(app.page)
    log_out(app.page)
