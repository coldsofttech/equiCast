"""Login workflow: several accounts."""

from __future__ import annotations

from typing import TYPE_CHECKING

import pytest

from tests.e2e.data import load
from tests.e2e.flows.account import (
    USERNAME,
    add_account,
    expect_signed_in,
    expect_signed_out,
    fill_credentials,
    log_out,
    open_menu_item,
    sign_in,
    tiles,
)
from tests.e2e.flows.profile import open_profile

if TYPE_CHECKING:
    from playwright.sync_api import Route

    from tests.e2e.fixtures.app import _App

pytestmark = pytest.mark.e2e

# The first account's password after the reset in the forgotten password journey.
_ACCOUNTS = load("accounts")
_FIRST_PASSWORD: str = _ACCOUNTS["new_password"]
_SECOND: str = _ACCOUNTS["second_username"]
_THIRD: str = _ACCOUNTS["third_username"]


def test_second_account_shows_two_tiles(app: _App) -> None:
    """A second account can be created, and two profile tiles are shown."""
    from playwright.sync_api import expect

    add_account(app.page, _SECOND)
    log_out(app.page)

    expect(tiles(app.page)).to_have_count(2)


def test_taken_username_is_refused(app: _App) -> None:
    """A username that is already taken is refused."""
    from playwright.sync_api import expect

    app.page.get_by_role("tab", name="Create account").click()
    fill_credentials(app.page, USERNAME)

    expect(app.page.get_by_role("alert")).to_be_visible()
    app.page.get_by_role("tab", name="Sign in").click()


def test_accounts_do_not_see_each_others_details(app: _App) -> None:
    """One account's name is never shown under another."""
    from playwright.sync_api import expect

    sign_in(app.page, USERNAME, _FIRST_PASSWORD)
    open_profile(app.page)
    app.page.get_by_label("First name").fill(_ACCOUNTS["first_name"])
    app.page.get_by_role("button", name="Save changes").click()
    expect(app.page.get_by_role("status")).to_contain_text("Saved")
    log_out(app.page)

    sign_in(app.page, _SECOND)
    open_profile(app.page)

    expect(app.page.get_by_label("First name")).to_have_value("")
    log_out(app.page)


def test_third_account_replaces_the_tiles(app: _App) -> None:
    """With three accounts, a username field replaces the tiles."""
    from playwright.sync_api import expect

    add_account(app.page, _THIRD)
    log_out(app.page)

    expect(app.page.get_by_label("Username")).to_be_visible()
    expect(app.page.get_by_label("Choose an account")).to_be_hidden()


def test_unknown_username_is_refused(app: _App) -> None:
    """An unknown username is refused."""
    from playwright.sync_api import expect

    sign_in(app.page, _ACCOUNTS["unknown_username"])

    expect(app.page.get_by_role("alert")).to_contain_text("invalid username or password")


def test_ended_session_returns_to_sign_in(app: _App) -> None:
    """When the session ends, you are returned to sign in and told why."""
    from playwright.sync_api import expect

    def end_session(route: Route) -> None:
        route.fulfill(status=401, headers={"WWW-Authenticate": "Bearer"}, json={"detail": "ended"})

    app.page.reload()
    sign_in(app.page, _THIRD)
    expect_signed_in(app.page)
    app.page.route("**/api/v1/**", end_session)

    open_menu_item(app.page, "Profile")

    expect_signed_out(app.page)
    expect(app.page.get_by_text("Your session ended. Sign in again.")).to_be_visible()
    app.page.unroute("**/api/v1/**")


def test_accounts_survive_closing_the_app(app: _App) -> None:
    """After closing and reopening the app, accounts and passwords still work."""
    app.restart()

    sign_in(app.page, USERNAME, _FIRST_PASSWORD)

    expect_signed_in(app.page)
    log_out(app.page)
