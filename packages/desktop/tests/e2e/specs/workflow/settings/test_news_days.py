"""How far back a holding's news goes. News is live."""

from __future__ import annotations

from datetime import UTC, datetime, timedelta
from typing import TYPE_CHECKING

import pytest

from tests.e2e.data import load
from tests.e2e.flows.search import LIVE_TIMEOUT, go_to, skip_if_unavailable
from tests.e2e.flows.settings import change

if TYPE_CHECKING:
    from playwright.sync_api import Page

pytestmark = [pytest.mark.e2e, pytest.mark.usefixtures("pause_after_test")]

_STOCK = load("market")["stock"]


@pytest.mark.parametrize("days", [7, 14, 30, 60, 90])
def test_news_stays_within_the_chosen_days(page: Page, days: int) -> None:
    """A holding shows only news from the chosen number of days."""
    from playwright.sync_api import expect

    change(page, {"News shown on holdings": str(days)})
    go_to(page, f"/holdings/{_STOCK}")

    card = page.locator(".news-card")
    expect(card).to_contain_text(f"Last {days} days", timeout=LIVE_TIMEOUT)
    expect(card).to_have_attribute("aria-busy", "false", timeout=LIVE_TIMEOUT)
    skip_if_unavailable(page)
    see_all = card.get_by_role("button", name="See all")
    if see_all.count():
        see_all.click()
        times = page.get_by_role("dialog").locator("time")
    else:
        times = card.locator("time")
    if not times.count():
        expect(card).to_contain_text(f"No news in the last {days} days.")
        return

    # A day of slack, as the window is counted in whole days.
    oldest = datetime.now(UTC) - timedelta(days=days + 1)
    for published in times.evaluate_all("items => items.map(item => item.dateTime)"):
        assert datetime.fromisoformat(published.replace("Z", "+00:00")) >= oldest
