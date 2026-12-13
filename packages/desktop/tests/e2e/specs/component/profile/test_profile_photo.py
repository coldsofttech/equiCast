"""Profile photo.

Choosing and removing a photo before it is saved.
"""

from __future__ import annotations

from typing import TYPE_CHECKING

import pytest

from tests.e2e.flows.photo import (
    HAS_PHOTO,
    choose_photo,
    choose_unreadable_photo,
    initials,
    preview,
)
from tests.e2e.flows.profile import (
    details_card,
    expect_details_saved,
    revisit_profile,
    save_details,
)

if TYPE_CHECKING:
    from playwright.sync_api import Page

pytestmark = pytest.mark.e2e


def test_chosen_photo_is_previewed_and_can_be_removed(page: Page) -> None:
    """A chosen photo is previewed, and Remove brings the initials back."""
    from playwright.sync_api import expect

    choose_photo(page)
    expect(preview(page)).to_have_attribute("style", HAS_PHOTO)
    expect(initials(page)).to_be_hidden()

    details_card(page).get_by_role("button", name="Remove").click()

    expect(initials(page)).to_be_visible()


def test_unsaved_photo_is_discarded(page: Page) -> None:
    """A photo that was not saved is gone on returning."""
    from playwright.sync_api import expect

    choose_photo(page)
    expect(preview(page)).to_have_attribute("style", HAS_PHOTO)

    revisit_profile(page)

    expect(initials(page)).to_be_visible()


def test_unreadable_file_shows_an_error(page: Page) -> None:
    """A file that is not an image is refused, and a good one clears the error."""
    from playwright.sync_api import expect

    choose_unreadable_photo(page)
    expect(details_card(page).get_by_role("alert")).to_contain_text("not an image")

    choose_photo(page)

    expect(details_card(page).get_by_role("alert")).to_be_hidden()


def test_removing_a_saved_photo_clears_the_saved_message(page: Page) -> None:
    """The saved message goes away when a saved photo is removed."""
    from playwright.sync_api import expect

    choose_photo(page)
    save_details(page)
    expect_details_saved(page)

    details_card(page).get_by_role("button", name="Remove").click()

    expect(details_card(page).get_by_role("status")).to_be_hidden()
