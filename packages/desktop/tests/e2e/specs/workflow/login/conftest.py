"""The shared app, and the rule that a failed step skips the steps after it."""

from __future__ import annotations

from pathlib import Path
from typing import TYPE_CHECKING

import pytest

from tests.e2e.fixtures.app import _App

if TYPE_CHECKING:
    from collections.abc import Generator, Iterator

    from playwright.sync_api import Browser

_failed: list[str] = []

# The files in the order they run: each carries on from where the one before left the app.
_ORDER = [
    "test_first_screen_layout.py",
    "test_first_screen_validation.py",
    "test_first_account.py",
    "test_forgot_password.py",
    "test_several_accounts.py",
    "test_deleting_accounts.py",
]


def pytest_collection_modifyitems(items: list[pytest.Item]) -> None:
    """Put this folder's tests in ``_ORDER``, leaving every other test where it is."""
    folder = Path(__file__).parent
    places = [index for index, item in enumerate(items) if item.path.parent == folder]
    ordered = sorted((items[index] for index in places), key=lambda i: _ORDER.index(i.path.name))
    for index, item in zip(places, ordered, strict=True):
        items[index] = item


@pytest.fixture(scope="package")
def app(browser: Browser, tmp_path_factory: pytest.TempPathFactory) -> Iterator[_App]:
    running = _App(browser, tmp_path_factory.mktemp("login"))
    running.open()
    yield running
    running.close()


def pytest_runtest_setup(item: pytest.Item) -> None:
    if _failed:
        pytest.skip(f"An earlier step failed: {_failed[0]}")


@pytest.hookimpl(wrapper=True)
def pytest_runtest_makereport(
    item: pytest.Item, call: pytest.CallInfo[None]
) -> Generator[None, pytest.TestReport, pytest.TestReport]:
    report = yield
    app = getattr(item, "funcargs", {}).get("app")
    if report.failed:
        _failed.append(item.name)
        if app is not None and report.when == "call":
            folder = item.config.rootpath / "test-results"
            app.page.screenshot(path=folder / f"{item.name}.png")
    return report
