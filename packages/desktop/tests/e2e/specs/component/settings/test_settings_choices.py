"""Limits on the refresh time, and the tax choices."""

from __future__ import annotations

from typing import TYPE_CHECKING

import pytest

from tests.e2e.flows.settings import (
    SETTINGS,
    choice,
    minutes,
    open_settings,
    press_save,
    save,
)

if TYPE_CHECKING:
    from playwright.sync_api import Page

pytestmark = pytest.mark.e2e


def _expect_refused(page: Page) -> None:
    from playwright.sync_api import expect

    assert not minutes(page).evaluate("input => input.validity.valid")
    press_save(page)
    expect(page.get_by_text("Saved", exact=True)).to_be_hidden()


@pytest.mark.parametrize("value", SETTINGS["invalid_minutes"])
def test_a_refresh_time_outside_the_limits_is_refused(page: Page, value: str) -> None:
    """A refresh time that is empty, too small, too large or not whole is not saved."""
    from playwright.sync_api import expect

    minutes(page).fill(value)
    _expect_refused(page)

    open_settings(page)
    expect(minutes(page)).not_to_have_value(value)


def test_letters_cannot_be_entered_as_a_refresh_time(page: Page) -> None:
    """Letters are not accepted as a refresh time."""
    minutes(page).fill("")
    minutes(page).press_sequentially("abc")

    _expect_refused(page)


@pytest.mark.parametrize("value", SETTINGS["valid_minutes"])
def test_the_smallest_and_largest_refresh_times_are_saved(page: Page, value: str) -> None:
    """The smallest and largest refresh times are saved."""
    from playwright.sync_api import expect

    minutes(page).fill(value)
    save(page)

    open_settings(page)
    expect(minutes(page)).to_have_value(value)


@pytest.mark.parametrize("band", ["basic", "higher", "additional"])
def test_each_tax_band_can_be_saved_for_the_uk(page: Page, band: str) -> None:
    """Each UK income tax band can be saved."""
    from playwright.sync_api import expect

    choice(page, "Tax residency").select_option("UK")
    choice(page, "Income tax band").select_option(band)
    save(page)

    open_settings(page)
    expect(choice(page, "Income tax band")).to_have_value(band)
