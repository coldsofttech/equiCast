"""The period a holding's chart opens on. Price history is live."""

from __future__ import annotations

from typing import TYPE_CHECKING

import pytest

from tests.e2e.data import load
from tests.e2e.flows.search import LIVE_TIMEOUT, go_to
from tests.e2e.flows.settings import SETTINGS, change, choice, open_settings

if TYPE_CHECKING:
    from playwright.sync_api import Locator, Page

pytestmark = [pytest.mark.e2e, pytest.mark.usefixtures("pause_after_test")]

_STOCK = load("market")["stock"]


def _period(page: Page, name: str) -> Locator:
    periods = page.get_by_role("group", name="Time period")
    return periods.get_by_role("button", name=name, exact=True)


@pytest.mark.parametrize("period", SETTINGS["options"]["Default prices series"])
def test_the_chart_opens_on_the_chosen_period(page: Page, period: str) -> None:
    """The AAPL chart opens on the chosen period."""
    from playwright.sync_api import expect

    change(page, {"Default prices series": period})

    go_to(page, f"/holdings/{_STOCK}")

    expect(_period(page, period)).to_have_attribute("aria-pressed", "true", timeout=LIVE_TIMEOUT)


def test_choosing_a_period_on_the_chart_keeps_the_setting(page: Page) -> None:
    """Picking another period on the chart does not change the saved default."""
    from playwright.sync_api import expect

    change(page, {"Default prices series": "1Y"})
    go_to(page, f"/holdings/{_STOCK}")
    _period(page, "1M").click(timeout=LIVE_TIMEOUT)
    expect(_period(page, "1M")).to_have_attribute("aria-pressed", "true")

    open_settings(page)
    expect(choice(page, "Default prices series")).to_have_value("1Y")
    go_to(page, f"/holdings/{_STOCK}")

    expect(_period(page, "1Y")).to_have_attribute("aria-pressed", "true", timeout=LIVE_TIMEOUT)
