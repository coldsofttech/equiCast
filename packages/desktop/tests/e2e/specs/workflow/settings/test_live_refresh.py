"""How often a holding's live price is fetched again. Prices are live."""

from __future__ import annotations

import re
import time
from typing import TYPE_CHECKING

import pytest

from tests.e2e.data import load
from tests.e2e.flows.search import LIVE_TIMEOUT, go_to
from tests.e2e.flows.settings import change

if TYPE_CHECKING:
    from collections.abc import Callable

    from playwright.sync_api import Page, Response, Route

pytestmark = [pytest.mark.e2e, pytest.mark.usefixtures("pause_after_test")]

_STOCK = load("market")["stock"]
_LIVE = re.compile(r"/live\?refresh_minutes=1$")


def _wait_for(page: Page, done: Callable[[], bool], seconds: float) -> None:
    deadline = time.monotonic() + seconds
    while not done():
        assert time.monotonic() < deadline, f"nothing happened within {seconds} seconds"
        page.wait_for_timeout(1000)


def _watch(page: Page) -> list[str]:
    """Open AAPL with a one minute refresh, collecting when each answer's price was fetched."""
    fetched: list[str] = []

    def record(response: Response) -> None:
        if _LIVE.search(response.url) and response.ok:
            updated = response.json().get("updated")
            if updated:
                fetched.append(updated)

    change(page, {}, refresh="1")
    # The page's timers can then be moved forward instead of waited for.
    page.clock.install()
    page.on("response", record)
    go_to(page, f"/holdings/{_STOCK}")
    _wait_for(page, lambda: bool(fetched), seconds=60)
    return fetched


def test_the_price_is_fetched_again_after_a_minute(page: Page) -> None:
    """With a one minute refresh the price is fetched again after a minute, and not before."""
    from playwright.sync_api import expect

    fetched = _watch(page)
    first, started = fetched[0], time.monotonic()
    price = page.get_by_role("status", name="Live price").first
    expect(price).to_contain_text("Updated", timeout=LIVE_TIMEOUT)

    _wait_for(page, lambda: fetched[-1] != first, seconds=100)

    # The first answer can be up to one poll old by the time it is seen.
    assert time.monotonic() - started >= 40


def test_a_failed_refresh_keeps_the_last_price_and_recovers(page: Page) -> None:
    """If refreshing fails the last price stays, and updates resume afterwards."""
    from playwright.sync_api import expect

    fetched = _watch(page)
    price = page.get_by_role("status", name="Live price").first
    expect(price).to_be_visible(timeout=LIVE_TIMEOUT)
    shown = price.inner_text()

    aborted: list[str] = []

    def fail(route: Route) -> None:
        aborted.append(route.request.url)
        route.abort()

    page.route(_LIVE, fail)
    page.clock.run_for(35_000)  # Two polls.
    _wait_for(page, lambda: len(aborted) >= 2, seconds=10)
    expect(price).to_have_text(shown, use_inner_text=True)

    page.unroute(_LIVE)
    answers = len(fetched)
    page.clock.run_for(15_000)
    _wait_for(page, lambda: len(fetched) > answers, seconds=40)
