"""One account holding AAPL, directly and in a pie, with its trades."""

from __future__ import annotations

from typing import TYPE_CHECKING

import pytest

from tests.e2e.fixtures.pause import pause_after_test
from tests.e2e.fixtures.signed_in import _signed_in
from tests.e2e.flows.balances import ensure_shown
from tests.e2e.flows.importing import create_investment_account, create_pie, import_file
from tests.e2e.flows.search import go_to
from tests.e2e.flows.settings import SETTINGS, change

if TYPE_CHECKING:
    from collections.abc import Iterator

    from playwright.sync_api import Browser, Page

    from tests.e2e.fixtures.app import _App

__all__ = ["pause_after_test"]

_PIE_TRADES = "date,ticker,type,no_of_shares,price_native,currency\n2024-02-01,AAPL,BUY,3,155,USD\n"


@pytest.fixture(scope="module")
def holdings_app(
    browser: Browser, tmp_path_factory: pytest.TempPathFactory
) -> Iterator[tuple[_App, str]]:
    """The app and the path of its account page."""
    for app in _signed_in(browser, tmp_path_factory):
        change(app.page, {"Transaction type": "per_transaction"})
        account = create_investment_account(app.page)
        import_file(app.page, SETTINGS["trades_csv"])
        create_pie(app.page, account)
        import_file(app.page, _PIE_TRADES, pie="Tech")
        yield app, account


@pytest.fixture
def account_path(holdings_app: tuple[_App, str]) -> str:
    return holdings_app[1]


@pytest.fixture
def page(holdings_app: tuple[_App, str]) -> Page:
    page = holdings_app[0].page
    page.keyboard.press("Escape")
    ensure_shown(page)
    go_to(page, "/help")
    return page
