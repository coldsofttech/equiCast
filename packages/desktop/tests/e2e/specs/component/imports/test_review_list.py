"""The positions listed for review: ticking, searching, filtering and sorting them."""

from __future__ import annotations

from typing import TYPE_CHECKING

import pytest

from tests.e2e.flows.import_review import (
    IMPORTS,
    commit_button,
    expect_tickers,
    review,
    tick,
)
from tests.e2e.flows.importing import create_investment_account, import_file

if TYPE_CHECKING:
    from playwright.sync_api import Locator, Page

pytestmark = [pytest.mark.e2e, pytest.mark.usefixtures("pause_after_test")]


def _review_two(page: Page) -> None:
    create_investment_account(page)
    review(page, IMPORTS["two_positions"])


def _filter(page: Page, label: str) -> Locator:
    return page.get_by_role("combobox", name=label, exact=True)


def test_ticking_changes_how_many_are_imported(page: Page) -> None:
    from playwright.sync_api import expect

    _review_two(page)
    button = commit_button(page)
    everything = page.get_by_role("checkbox", name="Select all shown")
    expect(button).to_have_text("Import 2 positions")

    tick(page, "AAPL").uncheck()
    expect(button).to_have_text("Import 1 position")

    everything.check()
    expect(button).to_have_text("Import 2 positions")

    everything.uncheck()
    expect(button).to_have_text("Import 0 positions")
    expect(button).to_be_disabled()


def test_searching_narrows_the_list(page: Page) -> None:
    from playwright.sync_api import expect

    _review_two(page)
    search = page.get_by_label("Search by ticker or name")

    search.fill("msf")
    expect_tickers(page, ["MSFT"])

    search.fill("zzz")
    expect(page.get_by_text("No positions match these filters.")).to_be_visible()


def test_the_holding_filter_separates_what_you_already_hold(page: Page) -> None:
    create_investment_account(page)
    import_file(page, IMPORTS["aapl_only"])
    review(page, IMPORTS["two_positions"])

    _filter(page, "Holding").select_option("held")
    expect_tickers(page, ["AAPL"])

    _filter(page, "Holding").select_option("new")
    expect_tickers(page, ["MSFT"])


def test_the_ticked_filter_follows_the_ticks(page: Page) -> None:
    _review_two(page)
    tick(page, "AAPL").uncheck()

    _filter(page, "Ticked for import").select_option("selected")
    expect_tickers(page, ["MSFT"])

    _filter(page, "Ticked for import").select_option("unselected")
    expect_tickers(page, ["AAPL"])


def test_columns_sort_both_ways(page: Page) -> None:
    from playwright.sync_api import expect

    _review_two(page)
    ready = page.get_by_role("table").filter(has=page.get_by_label("Select all shown"))
    holding = ready.get_by_role("columnheader", name="Holding")
    expect_tickers(page, ["AAPL", "MSFT"])

    holding.get_by_role("button").click()
    expect(holding).to_have_attribute("aria-sort", "descending")
    expect_tickers(page, ["MSFT", "AAPL"])

    shares = ready.get_by_role("columnheader", name="Shares")
    shares.get_by_role("button").click()
    expect(shares).to_have_attribute("aria-sort", "ascending")
    expect_tickers(page, ["MSFT", "AAPL"])

    shares.get_by_role("button").click()
    expect_tickers(page, ["AAPL", "MSFT"])
