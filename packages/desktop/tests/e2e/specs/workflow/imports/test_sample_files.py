"""Importing the sample Generic and Trading 212 exports. Symbols are looked up live."""

from __future__ import annotations

import re
from typing import TYPE_CHECKING

import pytest

from tests.e2e.flows.importing import (
    choose_file,
    create_investment_account,
    expect_review,
    fixture,
    import_file,
)
from tests.e2e.flows.search import LIVE_TIMEOUT, go_to
from tests.e2e.flows.settings import change

if TYPE_CHECKING:
    from playwright.sync_api import Page

pytestmark = [pytest.mark.e2e, pytest.mark.usefixtures("pause_after_test")]

_GENERIC = "Generic"
_T212 = "Trading 212"
_YEARS = ["2023", "2024", "2025"]


def _expect_shares(page: Page, ticker: str, shares: int) -> None:
    from playwright.sync_api import expect

    row = page.locator(".holding-position").filter(has_text=ticker)
    expected = re.compile(rf"(?<![\d.,]){shares} shares? ·")
    expect(row).to_contain_text(expected, timeout=LIVE_TIMEOUT)


@pytest.mark.parametrize(
    ("file", "source", "shares"),
    [
        ("generic/generic-average-price.csv", _GENERIC, 15),
        ("generic/generic-trades.csv", _GENERIC, 9),
        ("trading212/trading212-2023.csv", _T212, 1),
        ("trading212/trading212-2024.csv", _T212, 4),
        ("trading212/trading212-2025.csv", _T212, 5),
    ],
)
def test_a_sample_file_is_imported(page: Page, file: str, source: str, shares: int) -> None:
    """Each sample export imports, with the right number of Apple shares."""
    create_investment_account(page)

    import_file(page, fixture(file), source=source)

    _expect_shares(page, "AAPL", shares)


def test_trading_212_years_add_up(page: Page) -> None:
    """Importing one year after another adds each year's trades to the holding."""
    change(page, {"Transaction type": "per_transaction"})
    account = create_investment_account(page)

    for year in _YEARS:
        go_to(page, "/dashboard")
        import_file(page, fixture(f"trading212/trading212-{year}.csv"), source=_T212)

    go_to(page, account)
    _expect_shares(page, "AAPL", 10)


def test_unknown_isins_are_left_for_you_to_match(page: Page) -> None:
    """Instruments whose ISIN is not found are listed so a symbol can be chosen."""
    from playwright.sync_api import expect

    create_investment_account(page)

    choose_file(page, fixture("trading212/trading212-no-isin-match.csv"), _T212)
    expect_review(page)

    for ticker in ["ZZQA", "QXTB", "NOIS"]:
        expect(page.get_by_label(f"Symbol for {ticker}")).to_be_visible(timeout=LIVE_TIMEOUT)
