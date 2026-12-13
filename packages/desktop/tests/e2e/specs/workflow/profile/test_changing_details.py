"""Changing your name, username and photo."""

from __future__ import annotations

from typing import TYPE_CHECKING

import pytest

from tests.e2e.data import load
from tests.e2e.flows.account import USERNAME, add_account, log_out, sign_in, tiles
from tests.e2e.flows.photo import HAS_PHOTO, choose_photo, dock_avatar, preview
from tests.e2e.flows.profile import (
    expect_details_saved,
    expect_in_app,
    open_profile,
    save_details,
)
from tests.e2e.flows.search import go_to

if TYPE_CHECKING:
    from tests.e2e.fixtures.app import _App

pytestmark = pytest.mark.e2e

_ACCOUNTS = load("accounts")
_FIRST_NAME: str = _ACCOUNTS["first_name"]
_LAST_NAME: str = _ACCOUNTS["last_name"]
_NEW_USERNAME: str = _ACCOUNTS["new_username"]


def test_new_name_and_username_take_effect(account_app: _App) -> None:
    """A new name and username show across the app, and the old username is refused."""
    from playwright.sync_api import expect

    page = account_app.page
    open_profile(page)
    page.get_by_label("First name").fill(_FIRST_NAME)
    page.get_by_label("Last name").fill(_LAST_NAME)
    page.get_by_label("Username").fill(_NEW_USERNAME)
    save_details(page)
    expect_details_saved(page)

    go_to(page, "/dashboard")
    expect(page.get_by_role("main")).to_contain_text(f"{_FIRST_NAME} {_LAST_NAME}")
    page.get_by_role("button", name="Account menu").click()
    expect(page.get_by_role("menu")).to_contain_text(_NEW_USERNAME)

    account_app.restart()
    page = account_app.page
    expect(tiles(page).filter(has_text=USERNAME)).to_have_count(0)
    sign_in(page, _NEW_USERNAME)
    expect_in_app(page)
    open_profile(page)
    expect(page.get_by_label("First name")).to_have_value(_FIRST_NAME)
    expect(page.get_by_label("Last name")).to_have_value(_LAST_NAME)

    # With three accounts a username is typed, so the old one can be tried.
    for username in (_ACCOUNTS["second_username"], _ACCOUNTS["third_username"]):
        log_out(page)
        add_account(page, username)
    log_out(page)
    sign_in(page, USERNAME)

    expect(page.get_by_role("alert")).to_contain_text("invalid username or password")


def test_saved_photo_is_shown_and_kept(account_app: _App) -> None:
    """A saved photo shows in the dock and on the sign-in tile, also after reopening."""
    from playwright.sync_api import expect

    page = account_app.page
    open_profile(page)
    choose_photo(page)
    save_details(page)
    expect_details_saved(page)
    expect(dock_avatar(page)).to_have_attribute("style", HAS_PHOTO)

    log_out(page)
    expect(tiles(page).locator(".login-avatar-photo")).to_be_visible()

    account_app.restart()
    page = account_app.page
    expect(tiles(page).locator(".login-avatar-photo")).to_be_visible()
    sign_in(page)
    expect_in_app(page)
    open_profile(page)
    expect(preview(page)).to_have_attribute("style", HAS_PHOTO)
