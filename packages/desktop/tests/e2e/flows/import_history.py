"""The Transactions tab and the ticker mappings on the Import page."""

from __future__ import annotations

import re
from typing import TYPE_CHECKING

from tests.e2e.flows.search import go_to

if TYPE_CHECKING:
    from playwright.sync_api import Locator, Page


def open_import(page: Page) -> None:
    """Show the Import page afresh, so that its lists are read again."""
    from playwright.sync_api import expect

    go_to(page, "/dashboard")
    expect(page.get_by_role("heading", name="Dashboard")).to_be_visible()
    go_to(page, "/import")
    expect(page.get_by_role("heading", name="Import your positions")).to_be_visible()


def tab(page: Page, name: str) -> Locator:
    return page.get_by_role("tablist", name="Import", exact=True).get_by_role(
        "tab", name=name, exact=True
    )


def open_transactions(page: Page) -> None:
    open_import(page)
    tab(page, "Transactions").click()


def history(page: Page) -> Locator:
    return page.get_by_role("table", name="Imports")


def history_rows(page: Page) -> Locator:
    """The rows of imports, leaving out the details of an open one."""
    return history(page).locator("tbody tr").filter(has=page.locator(".import-transactions-toggle"))


def toggle(row: Locator) -> Locator:
    return row.locator(".import-transactions-toggle")


def detail_tab(page: Page, name: str) -> Locator:
    return page.get_by_role("tablist", name="Import details").get_by_role("tab", name=name)


def mapping_rows(page: Page) -> Locator:
    return page.get_by_role("table", name="Ticker mappings").locator("tbody tr")


def mapping_row(page: Page, ticker: str) -> Locator:
    exact = page.locator("strong", has_text=re.compile(rf"^{re.escape(ticker)}$"))
    return mapping_rows(page).filter(has=exact)


def mapping_symbol(page: Page, ticker: str) -> Locator:
    return page.get_by_label(f"Symbol for {ticker}", exact=True)


def mapping_button(page: Page, action: str, ticker: str) -> Locator:
    """The ``Save`` or ``Delete`` button of a mapping."""
    return page.get_by_role("button", name=f"{action} {ticker}", exact=True)
