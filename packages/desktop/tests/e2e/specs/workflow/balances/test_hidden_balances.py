"""What is masked on each screen. Prices are live."""

from __future__ import annotations

from typing import TYPE_CHECKING

import pytest

from tests.e2e.data import load
from tests.e2e.flows.balances import (
    check_hide_and_restore,
    expect_masked,
    hide_button,
    show_button,
)
from tests.e2e.flows.search import LIVE_TIMEOUT, go_to

if TYPE_CHECKING:
    from playwright.sync_api import Locator, Page

pytestmark = [pytest.mark.e2e, pytest.mark.usefixtures("pause_after_test")]

_STOCK = load("market")["stock"]


def _transaction(page: Page) -> Locator:
    return page.get_by_role("table", name="Transactions").locator("tbody tr").first


def test_dashboard_is_masked(page: Page) -> None:
    """The dashboard's net worth and account tiles are masked and restored."""
    go_to(page, "/dashboard")

    check_hide_and_restore(
        page, page.locator(".hero-figure"), page.locator(".account-tile-value").first
    )


def test_accounts_list_is_masked(page: Page) -> None:
    """Each account's figures are masked in the list and restored."""
    go_to(page, "/accounts")

    check_hide_and_restore(page, page.locator(".account-card-stats").first)


def test_account_page_is_masked(page: Page, account_path: str) -> None:
    """The account's totals, pie, holding and transactions are masked and restored."""
    go_to(page, account_path)
    figures = page.locator(".holding-figures")

    check_hide_and_restore(
        page,
        page.locator(".account-summary").first,
        figures.first,
        figures.last,
        _transaction(page),
    )


def test_pie_page_is_masked(page: Page, account_path: str) -> None:
    """The pie's totals, holding and transactions are masked and restored."""
    go_to(page, account_path)
    page.get_by_role("link", name="Tech", exact=True).click()

    check_hide_and_restore(
        page,
        page.locator(".account-summary").first,
        page.locator(".holding-figures").first,
        _transaction(page),
    )


def test_holding_page_masks_what_you_own_but_not_the_price(page: Page) -> None:
    """What you own is masked on a holding page, while the market price stays."""
    from playwright.sync_api import expect

    go_to(page, f"/holdings/{_STOCK}")
    price = page.get_by_role("status", name="Live price").first
    expect(price).to_be_visible(timeout=LIVE_TIMEOUT)

    check_hide_and_restore(
        page,
        page.locator(".account-summary").first,
        page.locator(".owned-shares-table tbody tr").first,
    )

    hide_button(page).click()
    expect(price).not_to_contain_text("•")
    page.evaluate("() => window.scrollTo(0, document.documentElement.scrollHeight)")
    expect_masked(page.locator(".compact-figures"))


def test_choice_stays_as_you_move_between_pages(page: Page, account_path: str) -> None:
    """Balances stay hidden as you move between pages."""
    from playwright.sync_api import expect

    go_to(page, "/dashboard")
    hide_button(page).click()

    for path, selector in (
        ("/accounts", ".account-card-stats"),
        (account_path, ".account-summary"),
        ("/dashboard", ".hero-figure"),
    ):
        go_to(page, path)
        expect(show_button(page)).to_be_visible()
        expect_masked(page.locator(selector).first)
