"""The list of past imports on the Transactions tab."""

from __future__ import annotations

from typing import TYPE_CHECKING

import pytest

from tests.e2e.flows.import_history import (
    detail_tab,
    history,
    history_rows,
    open_transactions,
    tab,
    toggle,
)
from tests.e2e.flows.import_review import IMPORTS
from tests.e2e.flows.importing import create_investment_account, import_file
from tests.e2e.flows.settings import change

if TYPE_CHECKING:
    from playwright.sync_api import Page

pytestmark = [pytest.mark.e2e, pytest.mark.usefixtures("pause_after_test")]


def _per_transaction_account(page: Page) -> None:
    change(page, {"Transaction type": "per_transaction"})
    create_investment_account(page)


def test_an_empty_list_leads_to_importing(page: Page) -> None:
    from playwright.sync_api import expect

    open_transactions(page)
    page.get_by_role("button", name="Import a file").click()

    expect(tab(page, "Import")).to_have_attribute("aria-selected", "true")


def test_a_row_opens_to_its_holdings_and_trades(page: Page) -> None:
    from playwright.sync_api import expect

    _per_transaction_account(page)
    import_file(page, IMPORTS["trades"])
    open_transactions(page)
    button = toggle(history_rows(page).first)

    button.click()
    expect(button).to_have_attribute("aria-expanded", "true")
    expect(detail_tab(page, "Holdings")).to_have_attribute("aria-selected", "true")
    expect(page.get_by_role("table", name="Holdings")).to_contain_text("AAPL")

    detail_tab(page, "Trades").click()
    expect(page.get_by_role("table", name="Trades").locator("tbody tr")).to_have_count(2)

    button.click()
    expect(page.get_by_role("tablist", name="Import details")).to_have_count(0)


def test_imports_sort_by_a_column(page: Page) -> None:
    from playwright.sync_api import expect

    _per_transaction_account(page)
    import_file(page, IMPORTS["trades"])
    import_file(page, IMPORTS["two_holdings_trades"])
    open_transactions(page)
    header = history(page).get_by_role("columnheader", name="Holdings")
    holdings = history_rows(page).first.locator("td.num").first

    header.get_by_role("button").click()
    expect(header).to_have_attribute("aria-sort", "descending")
    expect(holdings).to_have_text("2")

    header.get_by_role("button").click()
    expect(header).to_have_attribute("aria-sort", "ascending")
    expect(holdings).to_have_text("1")
