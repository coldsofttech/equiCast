"""The sections of the review, and what it says about rows that are not imported."""

from __future__ import annotations

import re
from typing import TYPE_CHECKING

import pytest

from tests.e2e.flows.import_review import IMPORTS, review, section, section_button
from tests.e2e.flows.importing import create_investment_account
from tests.e2e.flows.search import go_to

if TYPE_CHECKING:
    from playwright.sync_api import Page

pytestmark = [pytest.mark.e2e, pytest.mark.usefixtures("pause_after_test")]


@pytest.mark.parametrize("title", ["Ready to import", "Left out"])
def test_a_section_closes_and_opens(page: Page, title: str) -> None:
    from playwright.sync_api import expect

    create_investment_account(page)
    review(page, IMPORTS["with_a_bad_row"])
    button = section_button(page, title)
    expect(button).to_have_attribute("aria-expanded", "true")

    button.click()
    expect(button).to_have_attribute("aria-expanded", "false")
    expect(section(page, title)).to_have_count(0)

    button.click()
    expect(section(page, title)).to_be_visible()


def test_rows_that_are_not_trades_and_corporate_actions_are_reported(page: Page) -> None:
    from playwright.sync_api import expect

    create_investment_account(page)
    review(page, IMPORTS["split"], "Trading 212")

    expect(page.get_by_text(re.compile("Your file has a corporate action"))).to_contain_text("AAPL")
    button = section_button(page, "Not trades")
    expect(button).to_have_attribute("aria-expanded", "false")

    button.click()

    rows = page.get_by_role("table", name="Rows that are not trades")
    expect(rows).to_contain_text("Deposit")
    expect(rows).to_contain_text("Stock split open")


def test_a_review_without_a_file_goes_back_to_import(page: Page) -> None:
    from playwright.sync_api import expect

    go_to(page, "/import/review")

    expect(page.get_by_role("heading", name="Import your positions")).to_be_visible()
