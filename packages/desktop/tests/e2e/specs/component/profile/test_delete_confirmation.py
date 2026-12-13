"""Delete account.

The confirmation step.
"""

from __future__ import annotations

from typing import TYPE_CHECKING

import pytest

from tests.e2e.data import load
from tests.e2e.flows.profile import confirm_delete, delete_card

if TYPE_CHECKING:
    from playwright.sync_api import Page

pytestmark = pytest.mark.e2e


def test_cancelling_clears_the_password_and_error(page: Page) -> None:
    """Cancel closes the confirmation and forgets what was typed and said."""
    from playwright.sync_api import expect

    card = delete_card(page)
    field = card.get_by_label("Enter your password to confirm").first
    card.get_by_role("button", name="Delete account").click()
    field.fill(load("accounts")["wrong_password"])
    confirm_delete(page)
    expect(card.get_by_role("alert")).to_be_visible()

    card.get_by_role("button", name="Cancel").click()
    expect(field).to_be_hidden()
    card.get_by_role("button", name="Delete account").click()

    expect(field).to_have_value("")
    expect(card.get_by_role("alert")).to_be_hidden()
