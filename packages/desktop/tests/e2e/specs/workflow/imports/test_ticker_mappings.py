"""A broker's tickers are remembered, and the list on the Import page changes what is used next."""

from __future__ import annotations

from typing import TYPE_CHECKING

import pytest

from tests.e2e.fixtures.throttle import wait_for_turn
from tests.e2e.flows.import_history import (
    mapping_button,
    mapping_row,
    mapping_symbol,
    open_import,
)
from tests.e2e.flows.import_review import review, symbol_box
from tests.e2e.flows.importing import (
    create_investment_account,
    expect_shares,
    fixture,
    import_file,
)
from tests.e2e.flows.search import LIVE_TIMEOUT, go_to

if TYPE_CHECKING:
    from playwright.sync_api import Page

pytestmark = [pytest.mark.e2e, pytest.mark.usefixtures("pause_after_test")]

_SOURCE = "Trading 212"


def _first_import(page: Page) -> str:
    account = create_investment_account(page)
    import_file(page, fixture("trading212/trading212-2023.csv"), source=_SOURCE)
    return account


def _next_review(page: Page) -> None:
    review(page, fixture("trading212/trading212-2024.csv"), _SOURCE)


def test_a_match_is_remembered_for_the_next_import(page: Page) -> None:
    from playwright.sync_api import expect

    _first_import(page)
    open_import(page)
    expect(mapping_symbol(page, "AAPL")).to_have_value("AAPL")

    _next_review(page)

    expect(symbol_box(page, "AAPL")).to_have_value("AAPL")


def test_a_changed_mapping_is_used_next_time(page: Page) -> None:
    from playwright.sync_api import expect

    _first_import(page)
    open_import(page)
    mapping_symbol(page, "AAPL").fill("NVDA")
    wait_for_turn(2.0)
    mapping_button(page, "Save", "AAPL").click()
    expect(mapping_button(page, "Save", "AAPL")).to_be_disabled(timeout=LIVE_TIMEOUT)

    _next_review(page)

    expect(symbol_box(page, "AAPL")).to_have_value("NVDA")


def test_deleting_a_mapping_leaves_the_holding(page: Page) -> None:
    from playwright.sync_api import expect

    account = _first_import(page)
    open_import(page)

    mapping_button(page, "Delete", "AAPL").click()

    expect(mapping_row(page, "AAPL")).to_have_count(0)
    go_to(page, account)
    expect_shares(page, "AAPL", 1)
