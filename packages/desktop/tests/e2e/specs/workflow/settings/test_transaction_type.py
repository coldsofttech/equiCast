"""When the transaction type can be changed. Searches and prices are live."""

from __future__ import annotations

from typing import TYPE_CHECKING

import pytest

from tests.e2e.data import load
from tests.e2e.fixtures.throttle import wait_for_turn
from tests.e2e.flows.importing import create_investment_account, import_file
from tests.e2e.flows.search import SLOW_TIMEOUT, go_to, skip_if_unavailable
from tests.e2e.flows.settings import (
    SETTINGS,
    change,
    choice,
    expect_values,
    open_settings,
    press_save,
)

if TYPE_CHECKING:
    from playwright.sync_api import Page

pytestmark = [pytest.mark.e2e, pytest.mark.usefixtures("pause_after_test")]

_STOCK = load("market")["stock"]
# The least time between two live calls, in seconds, across every worker.
_PAUSE = 5.0
_OTHER = {"average_cost": "per_transaction", "per_transaction": "average_cost"}


@pytest.mark.parametrize("kind", list(_OTHER))
def test_a_holding_without_shares_can_be_added_under_either_type(page: Page, kind: str) -> None:
    """A holding can be added by hand under either type, and the type can still be changed."""
    from playwright.sync_api import expect

    if kind != "average_cost":
        change(page, {"Transaction type": kind})
    account = create_investment_account(page)
    go_to(page, account)
    page.get_by_role("button", name="Add Holding").click()
    form = page.get_by_role("dialog", name="Add holding")
    form.get_by_role("searchbox").fill(_STOCK)
    wait_for_turn(_PAUSE)
    form.get_by_role("searchbox").press("Enter")
    found = form.get_by_role("button").filter(has_text=_STOCK).first
    expect(found).to_be_visible(timeout=SLOW_TIMEOUT)
    skip_if_unavailable(page)
    wait_for_turn(_PAUSE)
    # The screen says nothing when saving fails, so the answer itself is checked.
    with page.expect_response(
        lambda r: r.request.method == "POST" and r.url.endswith("/holdings"), timeout=SLOW_TIMEOUT
    ) as saved:
        found.click()
    assert saved.value.ok, f"{saved.value.status}: {saved.value.text()}"
    held = page.locator(".holding-position").filter(has_text=_STOCK)
    expect(held).to_be_visible(timeout=SLOW_TIMEOUT)

    change(page, {"Transaction type": _OTHER[kind]})


@pytest.mark.parametrize(
    ("kind", "file"), [("average_cost", "positions_csv"), ("per_transaction", "trades_csv")]
)
def test_the_type_cannot_change_while_you_hold_shares(page: Page, kind: str, file: str) -> None:
    """The type cannot be changed while shares are held, and the holding is unaffected."""
    from playwright.sync_api import expect

    if kind != "average_cost":
        change(page, {"Transaction type": kind})
    account = create_investment_account(page)
    import_file(page, SETTINGS[file])
    open_settings(page)

    choice(page, "Transaction type").select_option(_OTHER[kind])
    press_save(page)

    expect(page.get_by_role("alert")).to_contain_text("cannot be changed while any account")
    open_settings(page)
    expect_values(page, {"Transaction type": kind}, SETTINGS["default_minutes"])
    go_to(page, account)
    expect(page.locator(".holding-position").filter(has_text=_STOCK)).to_be_visible()
