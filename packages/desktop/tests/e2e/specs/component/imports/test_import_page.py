"""The Import page: reaching it, its tabs, its templates and its pickers."""

from __future__ import annotations

from pathlib import Path
from typing import TYPE_CHECKING

import pytest

from tests.e2e.flows.account import open_menu_item
from tests.e2e.flows.import_history import open_import, tab
from tests.e2e.flows.importing import create_investment_account

if TYPE_CHECKING:
    from playwright.sync_api import Page

pytestmark = pytest.mark.e2e


def test_import_opens_from_the_account_menu(page: Page) -> None:
    from playwright.sync_api import expect

    open_menu_item(page, "Import")

    expect(page.get_by_role("heading", name="Import your positions")).to_be_visible()
    expect(tab(page, "Import")).to_have_attribute("aria-selected", "true")


def test_the_tabs_switch(page: Page) -> None:
    from playwright.sync_api import expect

    open_import(page)
    tab(page, "Transactions").click()

    expect(page.get_by_text("No imports yet")).to_be_visible()
    expect(page.get_by_role("heading", name="Ticker mappings")).to_be_hidden()

    tab(page, "Import").click()

    expect(page.get_by_role("heading", name="Ticker mappings")).to_be_visible()


def test_without_an_account_there_is_nothing_to_import_into(page: Page) -> None:
    from playwright.sync_api import expect

    open_import(page)

    expect(page.get_by_text("Add an account first")).to_be_visible()
    expect(page.get_by_role("button", name="Import…")).to_have_count(0)


def test_every_account_can_be_chosen(page: Page) -> None:
    from playwright.sync_api import expect

    for name in ["ISA", "SIPP"]:
        create_investment_account(page, name)

    open_import(page)

    options = page.get_by_role("combobox", name="Account").locator("option")
    expect(options).to_have_count(2)
    for name in ["ISA", "SIPP"]:
        expect(options.filter(has_text=name)).to_have_count(1)


@pytest.mark.parametrize(
    ("link", "header"),
    [
        ("Download a template", "ticker,no_of_shares,average_price"),
        ("Download a trades template", "date,ticker,type,no_of_shares,price_native"),
    ],
)
def test_a_template_downloads(page: Page, link: str, header: str) -> None:
    create_investment_account(page)
    open_import(page)

    with page.expect_download() as download:
        page.get_by_role("link", name=link).click()

    assert Path(download.value.path()).read_text(encoding="utf-8").startswith(header)


def test_the_file_types_are_offered(page: Page) -> None:
    from playwright.sync_api import expect

    create_investment_account(page)
    open_import(page)
    page.get_by_role("button", name="Import…").click()

    types = page.get_by_role("list", name="File types").get_by_role("button")
    expect(types).to_have_count(3)
    for index, name in enumerate(["Auto-detect", "Generic", "Trading 212"]):
        expect(types.nth(index)).to_contain_text(name)

    page.keyboard.press("Escape")

    expect(types).to_have_count(0)
