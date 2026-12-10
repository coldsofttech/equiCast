"""The ticker mappings list on the Import page."""

from __future__ import annotations

from typing import TYPE_CHECKING

import pytest

from tests.e2e.flows.import_history import (
    mapping_button,
    mapping_symbol,
    open_import,
)
from tests.e2e.flows.importing import create_investment_account, fixture, import_file

if TYPE_CHECKING:
    from playwright.sync_api import Page

pytestmark = [pytest.mark.e2e, pytest.mark.usefixtures("pause_after_test")]


def test_there_are_no_mappings_to_begin_with(page: Page) -> None:
    from playwright.sync_api import expect

    open_import(page)

    expect(page.get_by_text("No mappings saved yet.")).to_be_visible()

    page.get_by_label("Search mappings").fill("zzz")

    expect(page.get_by_text("No mappings match.")).to_be_visible()


def test_save_waits_for_a_changed_symbol(page: Page) -> None:
    from playwright.sync_api import expect

    create_investment_account(page)
    import_file(page, fixture("trading212/trading212-2023.csv"), source="Trading 212")
    open_import(page)
    box = mapping_symbol(page, "AAPL")
    save = mapping_button(page, "Save", "AAPL")
    expect(save).to_be_disabled()

    box.fill("MSFT")
    expect(save).to_be_enabled()

    box.fill("AAPL")
    expect(save).to_be_disabled()
