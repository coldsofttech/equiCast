"""Changing the default currency. Prices and exchange rates are live."""

from __future__ import annotations

import re
import time
from typing import TYPE_CHECKING

import pytest

from tests.e2e.data import load
from tests.e2e.flows.importing import create_investment_account, create_pie, import_file
from tests.e2e.flows.search import LIVE_TIMEOUT, go_to
from tests.e2e.flows.settings import SETTINGS, change

if TYPE_CHECKING:
    from playwright.sync_api import Locator, Page

pytestmark = [pytest.mark.e2e, pytest.mark.usefixtures("pause_after_test")]

_STOCK = load("market")["stock"]
# Wide bounds on how many dollars a pound has bought, as the rate is live.
_LOW, _HIGH = 1.05, 1.7


def _amount(locator: Locator, symbol: str) -> float:
    """The money shown, once it has stopped changing as live prices arrive."""
    from playwright.sync_api import expect

    expect(locator).to_contain_text(symbol, timeout=LIVE_TIMEOUT)
    seen = ""
    for _ in range(6):
        text = locator.inner_text()
        if text == seen:
            break
        seen = text
        time.sleep(3.5)  # Longer than the app waits before asking for prices again.
    return float(re.sub(r"[^\d.]", "", seen))


def _amounts(page: Page, account: str, symbol: str) -> list[float]:
    """The account's value in the list, the pie's value, and the holding's value."""
    go_to(page, "/accounts")
    listed = _amount(page.locator(".account-card dd").first, symbol)
    go_to(page, account)
    pie = _amount(page.locator(".holding-figures strong").first, symbol)
    go_to(page, f"/holdings/{_STOCK}")
    value = page.locator(".owned-shares-table tbody tr").first.locator("td").nth(5)
    return [listed, pie, _amount(value, symbol)]


def _holding_in_a_pie(page: Page) -> str:
    account = create_investment_account(page)
    create_pie(page, account)
    import_file(page, SETTINGS["positions_csv"], pie="Tech")
    return account


def test_a_new_currency_converts_what_you_own_and_back(page: Page) -> None:
    """Changing currency converts accounts, pies and holdings, and changing back restores them."""
    from playwright.sync_api import expect

    account = _holding_in_a_pie(page)
    pounds = _amounts(page, account, "£")

    change(page, {"Default currency": "USD"})
    expect(page.locator(".dock .chip")).to_have_text("USD")
    dollars = _amounts(page, account, "$")
    for before, after in zip(pounds, dollars, strict=True):
        assert _LOW < after / before < _HIGH

    change(page, {"Default currency": "GBP"})
    assert _amounts(page, account, "£") == pytest.approx(pounds, rel=0.03)


def test_new_accounts_use_the_chosen_currency(page: Page) -> None:
    """An account created after the change is shown in the new currency."""
    from playwright.sync_api import expect

    change(page, {"Default currency": "USD"})
    create_investment_account(page)

    expect(page.locator(".account-card dd").first).to_contain_text("$")
