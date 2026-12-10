"""Importing files under each transaction type. Symbols are looked up live."""

from __future__ import annotations

from typing import TYPE_CHECKING

import pytest

from tests.e2e.flows.importing import (
    choose_file,
    create_investment_account,
    expect_review,
    import_file,
    open_sections,
)
from tests.e2e.flows.search import LIVE_TIMEOUT
from tests.e2e.flows.settings import SETTINGS, change

if TYPE_CHECKING:
    from playwright.sync_api import Page

pytestmark = [pytest.mark.e2e, pytest.mark.usefixtures("pause_after_test")]

_TYPES = ["average_cost", "per_transaction"]
_HEADERS = {
    "average_cost": "ticker,no_of_shares,average_price",
    "per_transaction": "date,ticker,type,no_of_shares,price_native",
}
_GOOD_ROWS = {"average_cost": "AAPL,10,150", "per_transaction": "2024-01-15,AAPL,BUY,10,150"}
_BAD_ROWS = {"average_cost": "bad_positions", "per_transaction": "bad_trades"}


def _account_using(page: Page, kind: str) -> None:
    if kind != "average_cost":
        change(page, {"Transaction type": kind})
    create_investment_account(page)


@pytest.mark.parametrize(
    ("kind", "file", "shares"),
    [
        ("average_cost", "positions_csv", "10"),
        ("average_cost", "trades_csv", "6"),
        ("per_transaction", "trades_csv", "6"),
    ],
)
def test_a_valid_file_is_imported(page: Page, kind: str, file: str, shares: str) -> None:
    """A valid file for the transaction type adds the right number of shares."""
    from playwright.sync_api import expect

    _account_using(page, kind)

    import_file(page, SETTINGS[file])

    row = page.locator(".holding-position").filter(has_text="AAPL")
    expect(row).to_contain_text(shares, timeout=LIVE_TIMEOUT)


@pytest.mark.parametrize("kind", _TYPES)
def test_a_file_without_a_required_column_is_refused(page: Page, kind: str) -> None:
    """A file missing a required column is refused, naming the column."""
    from playwright.sync_api import expect

    _account_using(page, kind)
    content, column = SETTINGS["missing_column"][kind]

    choose_file(page, content)

    expect(page.get_by_role("alert")).to_contain_text(column, timeout=LIVE_TIMEOUT)


@pytest.mark.parametrize("kind", _TYPES)
def test_bad_rows_are_listed_with_the_reason(page: Page, kind: str) -> None:
    """Each bad row is listed with why it was left out."""
    from playwright.sync_api import expect

    _account_using(page, kind)
    cases = SETTINGS[_BAD_ROWS[kind]]
    rows = [_HEADERS[kind], _GOOD_ROWS[kind], *(row for row, _ in cases)]

    choose_file(page, "\n".join(rows) + "\n")
    expect_review(page)
    open_sections(page)

    for _, reason in cases:
        expect(page.locator("body")).to_contain_text(reason)


def test_per_transaction_refuses_a_file_of_positions(page: Page) -> None:
    """Per-transaction accounts refuse a file of positions and import nothing."""
    from playwright.sync_api import expect

    _account_using(page, "per_transaction")

    choose_file(page, SETTINGS["positions_csv"])

    expect(page.get_by_role("alert")).to_contain_text(
        "a file of positions cannot be imported", timeout=LIVE_TIMEOUT
    )
    page.get_by_role("tab", name="Transactions").click()
    expect(page.get_by_text("No imports yet")).to_be_visible()


@pytest.mark.parametrize(("kind", "shown"), [("average_cost", True), ("per_transaction", False)])
def test_the_review_says_when_trades_are_folded(page: Page, kind: str, shown: bool) -> None:
    """Only average cost warns that trades are folded into one position."""
    from playwright.sync_api import expect

    _account_using(page, kind)

    choose_file(page, SETTINGS["trades_csv"])
    expect_review(page)

    note = page.get_by_role("note").filter(has_text="folded into one position")
    expect(note).to_have_count(1 if shown else 0)
