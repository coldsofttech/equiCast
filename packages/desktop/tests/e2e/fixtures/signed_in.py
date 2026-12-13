"""Apps of their own, each with one account."""

from __future__ import annotations

from typing import TYPE_CHECKING

import pytest

from tests.e2e.fixtures.app import _App
from tests.e2e.flows.account import create_account

if TYPE_CHECKING:
    from collections.abc import Iterator

    from playwright.sync_api import Browser


def _signed_in(browser: Browser, folder: pytest.TempPathFactory) -> Iterator[_App]:
    running = _App(browser, folder.mktemp("signed_in"))
    running.open()
    create_account(running.page)
    yield running
    running.close()


@pytest.fixture(scope="module")
def signed_in_app(browser: Browser, tmp_path_factory: pytest.TempPathFactory) -> Iterator[_App]:
    yield from _signed_in(browser, tmp_path_factory)


@pytest.fixture
def account_app(browser: Browser, tmp_path_factory: pytest.TempPathFactory) -> Iterator[_App]:
    """An app for one test alone, for a journey that changes the account."""
    yield from _signed_in(browser, tmp_path_factory)


@pytest.fixture(scope="session")
def search_app(browser: Browser, tmp_path_factory: pytest.TempPathFactory) -> Iterator[_App]:
    """One app for every search test, so that what it has cached is not asked for again."""
    yield from _signed_in(browser, tmp_path_factory)
