"""Creating accounts and pies, and importing a CSV through the screens."""

from __future__ import annotations

import re
from pathlib import Path
from typing import TYPE_CHECKING

from tests.e2e.fixtures.throttle import wait_for_turn
from tests.e2e.flows.search import LIVE_TIMEOUT, SLOW_TIMEOUT, go_to, skip_if_unavailable

if TYPE_CHECKING:
    from playwright.sync_api import Page

# The sample exports shared with the core and api tests.
_FIXTURES = Path(__file__).resolve().parents[5] / "tests" / "fixtures" / "imports"
# The least time between two files being read, in seconds, as each looks its symbols up live.
_PAUSE = 5.0


def create_investment_account(page: Page, name: str = "ISA") -> str:
    """Create an account and give the path of its page."""
    go_to(page, "/accounts")
    page.get_by_role("button", name="Create account").click()
    form = page.get_by_role("dialog", name="Create account")
    form.get_by_label("Name").fill(name)
    form.get_by_role("button", name="Create account").click()
    link = page.get_by_role("link", name=name, exact=True)
    href = link.get_attribute("href")
    assert href
    return href.lstrip("#")


def create_pie(page: Page, account: str, name: str = "Tech") -> None:
    from playwright.sync_api import expect

    go_to(page, account)
    page.get_by_role("button", name="Add Pie").click()
    form = page.get_by_role("dialog", name="Add pie")
    form.get_by_label("Name").fill(name)
    form.get_by_role("button", name="Add pie").click()
    expect(form).to_be_hidden()


def fixture(name: str) -> str:
    return (_FIXTURES / name).read_text(encoding="utf-8")


def choose_file(page: Page, content: str, source: str = "Generic") -> None:
    """Pick a CSV of this file type for the first account. The next screen depends on the file."""
    from playwright.sync_api import expect

    go_to(page, "/dashboard")
    go_to(page, "/import")
    button = page.get_by_role("button", name="Import…")
    # A failed check records what the page showed; a failed click does not.
    expect(button).to_be_visible(timeout=SLOW_TIMEOUT)
    button.click()
    with page.expect_file_chooser() as chooser:
        page.get_by_role("list", name="File types").get_by_role("button").filter(
            has_text=source
        ).click()
    wait_for_turn(_PAUSE)
    chooser.value.set_files(
        files={"name": "positions.csv", "mimeType": "text/csv", "buffer": content.encode()}
    )


def expect_review(page: Page) -> None:
    from playwright.sync_api import expect

    title = page.locator("#import-review-title")
    answer = title.or_(page.get_by_role("alert")).first
    expect(answer).to_be_visible(timeout=LIVE_TIMEOUT)
    skip_if_unavailable(page)
    expect(title).to_be_visible()


def open_sections(page: Page) -> None:
    """Open every closed section of the review, so all its rows can be read."""
    closed = page.locator(".import-accordion-button[aria-expanded='false']")
    while closed.count():
        closed.first.click()


def commit(page: Page) -> None:
    from playwright.sync_api import expect

    button = page.get_by_role("button", name=re.compile(r"^Import \d+"))
    expect(button).to_be_enabled(timeout=LIVE_TIMEOUT)
    button.click()
    expect(page.locator("#account-title")).to_be_visible(timeout=SLOW_TIMEOUT)


def expect_shares(page: Page, ticker: str, shares: int) -> None:
    from playwright.sync_api import expect

    row = page.locator(".holding-position").filter(has_text=ticker)
    expected = re.compile(rf"(?<![\d.,]){shares} shares? ·")
    expect(row).to_contain_text(expected, timeout=LIVE_TIMEOUT)


def import_file(page: Page, content: str, pie: str | None = None, source: str = "Generic") -> None:
    choose_file(page, content, source)
    expect_review(page)
    if pie:
        page.get_by_label("Destination for AAPL").select_option(label=pie)
    commit(page)
