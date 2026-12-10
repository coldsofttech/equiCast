"""What is chosen on the review is what gets imported."""

from __future__ import annotations

import re
from typing import TYPE_CHECKING

import pytest

from tests.e2e.flows.import_history import mapping_symbol, open_import
from tests.e2e.flows.import_review import (
    IMPORTS,
    commit_button,
    expect_tickers,
    review,
    set_symbol,
    tick,
)
from tests.e2e.flows.importing import (
    commit,
    create_investment_account,
    create_pie,
    expect_shares,
)
from tests.e2e.flows.search import LIVE_TIMEOUT

if TYPE_CHECKING:
    from playwright.sync_api import Page

pytestmark = [pytest.mark.e2e, pytest.mark.usefixtures("pause_after_test")]


def _expect_not_held(page: Page, ticker: str) -> None:
    from playwright.sync_api import expect

    expect(page.locator(".holding-position").filter(has_text=ticker)).to_have_count(0)


def test_an_unticked_holding_is_not_imported(page: Page) -> None:
    create_investment_account(page)
    review(page, IMPORTS["two_positions"])

    tick(page, "MSFT").uncheck()
    commit(page)

    expect_shares(page, "AAPL", 10)
    _expect_not_held(page, "MSFT")


def test_a_chosen_pie_receives_the_holding(page: Page) -> None:
    account = create_investment_account(page)
    create_pie(page, account)
    review(page, IMPORTS["aapl_only"])

    page.get_by_label("Destination for AAPL").select_option(label="Tech")
    commit(page)
    page.get_by_role("link", name=re.compile("Tech")).first.click()

    expect_shares(page, "AAPL", 10)


def test_a_corrected_symbol_is_what_gets_saved(page: Page) -> None:
    from playwright.sync_api import expect

    # Instruments are listed for a generic file only when there is a pie to put them in.
    account = create_investment_account(page)
    create_pie(page, account)
    review(page, IMPORTS["two_positions"])

    set_symbol(page, "MSFT", "NVDA")
    expect_tickers(page, ["AAPL", "NVDA"])
    expect(commit_button(page)).to_be_enabled(timeout=LIVE_TIMEOUT)
    commit(page)

    expect_shares(page, "NVDA", 5)
    _expect_not_held(page, "MSFT")
    open_import(page)
    expect(mapping_symbol(page, "MSFT")).to_have_value("NVDA")
