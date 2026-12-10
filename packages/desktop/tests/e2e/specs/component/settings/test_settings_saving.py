"""Keeping, discarding and separating saved settings."""

from __future__ import annotations

from typing import TYPE_CHECKING

import pytest

from tests.e2e.flows.account import USERNAME, add_account, log_out, sign_in
from tests.e2e.flows.settings import (
    SETTINGS,
    change,
    choice,
    expect_values,
    minutes,
    open_settings,
)

if TYPE_CHECKING:
    from playwright.sync_api import Page

    from tests.e2e.fixtures.app import _App

pytestmark = pytest.mark.e2e

_CHANGED = {**SETTINGS["defaults"], **SETTINGS["changed"]}


def test_saved_settings_survive_leaving_restarting_and_signing_in(account_app: _App) -> None:
    """Every saved setting is kept after leaving the screen, restarting and signing in."""
    change(account_app.page, SETTINGS["changed"], refresh="10")

    open_settings(account_app.page)
    expect_values(account_app.page, _CHANGED, "10")

    account_app.restart()
    sign_in(account_app.page)
    open_settings(account_app.page)
    expect_values(account_app.page, _CHANGED, "10")


def test_leaving_without_saving_keeps_the_old_values(page: Page) -> None:
    """Changes that were not saved are dropped."""
    for label, value in SETTINGS["changed"].items():
        choice(page, label).select_option(value)
    minutes(page).fill("10")

    open_settings(page)

    expect_values(page, SETTINGS["defaults"], SETTINGS["default_minutes"])


def test_settings_belong_to_one_account(account_app: _App) -> None:
    """One account's settings do not change another's."""
    page = account_app.page
    change(page, SETTINGS["changed"], refresh="10")

    log_out(page)
    add_account(page, "sam")
    open_settings(page)
    expect_values(page, SETTINGS["defaults"], SETTINGS["default_minutes"])

    log_out(page)
    sign_in(page, USERNAME)
    open_settings(page)
    expect_values(page, _CHANGED, "10")
