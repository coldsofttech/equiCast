"""One user's imports and ticker mappings are not shown to another."""

from __future__ import annotations

from typing import TYPE_CHECKING

import pytest

from tests.e2e.flows.account import add_account, log_out
from tests.e2e.flows.import_history import mapping_row, open_import, open_transactions
from tests.e2e.flows.importing import create_investment_account, fixture, import_file

if TYPE_CHECKING:
    from playwright.sync_api import Page

pytestmark = [pytest.mark.e2e, pytest.mark.usefixtures("pause_after_test")]


def test_another_user_sees_neither_history_nor_mappings(page: Page) -> None:
    from playwright.sync_api import expect

    create_investment_account(page)
    import_file(page, fixture("trading212/trading212-2023.csv"), source="Trading 212")
    open_import(page)
    expect(mapping_row(page, "AAPL")).to_have_count(1)

    log_out(page)
    add_account(page, "second_user")

    open_import(page)
    expect(page.get_by_text("No mappings saved yet.")).to_be_visible()
    open_transactions(page)
    expect(page.get_by_text("No imports yet")).to_be_visible()
