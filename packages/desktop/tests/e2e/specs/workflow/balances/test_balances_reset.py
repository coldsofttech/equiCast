"""When hidden balances are shown again."""

from __future__ import annotations

from typing import TYPE_CHECKING

import pytest

from tests.e2e.flows.account import add_account, expect_signed_in, log_out, sign_in
from tests.e2e.flows.balances import hide_button

if TYPE_CHECKING:
    from tests.e2e.fixtures.app import _App

pytestmark = pytest.mark.e2e


@pytest.mark.parametrize("way", ["reload", "restart"])
def test_balances_show_again_after_closing(account_app: _App, way: str) -> None:
    """Hiding is not saved, so a reload or restart shows balances again."""
    from playwright.sync_api import expect

    hide_button(account_app.page).click()

    if way == "reload":
        account_app.page.reload()
    else:
        account_app.restart()
    sign_in(account_app.page)
    expect_signed_in(account_app.page)

    expect(hide_button(account_app.page)).to_be_visible()


def test_another_account_starts_with_balances_shown(account_app: _App) -> None:
    """Signing in to another account starts with balances shown."""
    from playwright.sync_api import expect

    page = account_app.page
    hide_button(page).click()

    log_out(page)
    add_account(page, "sam")

    expect(hide_button(page)).to_be_visible()
