"""Every import is listed on the Transactions tab with what it added."""

from __future__ import annotations

from typing import TYPE_CHECKING

import pytest

from tests.e2e.flows.import_history import (
    detail_tab,
    history_rows,
    open_transactions,
    toggle,
)
from tests.e2e.flows.import_review import IMPORTS, review, section, section_button
from tests.e2e.flows.importing import create_investment_account, import_file
from tests.e2e.flows.settings import change

if TYPE_CHECKING:
    from playwright.sync_api import Page

pytestmark = [pytest.mark.e2e, pytest.mark.usefixtures("pause_after_test")]


def _import_trades(page: Page) -> str:
    change(page, {"Transaction type": "per_transaction"})
    account = create_investment_account(page)
    import_file(page, IMPORTS["trades"])
    return account


def test_an_import_is_listed_with_its_account_and_counts(page: Page) -> None:
    from playwright.sync_api import expect

    account = _import_trades(page)
    open_transactions(page)

    rows = history_rows(page)
    expect(rows).to_have_count(1)
    counts = rows.first.locator("td.num")
    expect(counts.nth(0)).to_have_text("1")
    expect(counts.nth(1)).to_have_text("2")

    rows.first.get_by_role("link", name="ISA", exact=True).click()

    expect(page.locator("#account-title")).to_be_visible()
    assert page.url.endswith(account)


def test_the_details_match_the_file(page: Page) -> None:
    from playwright.sync_api import expect

    _import_trades(page)
    open_transactions(page)
    toggle(history_rows(page).first).click()
    expect(page.get_by_role("table", name="Holdings")).to_contain_text("AAPL")

    detail_tab(page, "Trades").click()

    trades = page.get_by_role("table", name="Trades").locator("tbody tr")
    expect(trades).to_have_count(2)
    for side in ["BUY", "SELL"]:
        expect(trades.filter(has_text=side)).to_have_count(1)


def test_trades_imported_before_are_not_added_again(page: Page) -> None:
    from playwright.sync_api import expect

    _import_trades(page)

    review(page, IMPORTS["more_trades"])

    expect(section_button(page, "Trades to add")).to_contain_text("1")
    expect(section_button(page, "Already imported")).to_contain_text("2")
    section_button(page, "Already imported").click()
    expect(section(page, "Already imported").locator("tbody tr")).to_have_count(2)
