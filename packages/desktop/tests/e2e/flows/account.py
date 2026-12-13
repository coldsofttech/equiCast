"""Creating accounts, answering security questions and signing in."""

from __future__ import annotations

from typing import TYPE_CHECKING

from tests.e2e.data import load

if TYPE_CHECKING:
    from playwright.sync_api import Locator, Page

_ACCOUNTS = load("accounts")
USERNAME: str = _ACCOUNTS["username"]
PASSWORD: str = _ACCOUNTS["password"]
ANSWERS = tuple(_ACCOUNTS["answers"])


def password_field(page: Page) -> Locator:
    return page.get_by_label("Password", exact=True)


def fill_credentials(page: Page, username: str = USERNAME, password: str = PASSWORD) -> None:
    """Fill "Create your account" and press Continue, which saves the account."""
    from playwright.sync_api import expect

    expect(page.get_by_role("heading", name="Create your account")).to_be_visible()
    page.get_by_label("Username").fill(username)
    password_field(page).fill(password)
    page.get_by_role("button", name="Continue").click()


def expect_questions(page: Page) -> None:
    from playwright.sync_api import expect

    heading = page.get_by_role("heading", name="Set your security questions")
    expect(heading).to_be_visible()


def answer(page: Page, number: int) -> Locator:
    return page.get_by_label(f"Answer {number}", exact=True)


def question(page: Page, number: int) -> Locator:
    # By role: the text of the label also includes every option.
    return page.get_by_role("combobox", name=f"Question {number}", exact=True)


def fill_answers(page: Page, answers: tuple[str, ...] = ANSWERS) -> None:
    expect_questions(page)
    for number, text in enumerate(answers, start=1):
        answer(page, number).fill(text)


def save_answers(page: Page) -> None:
    page.get_by_role("button", name="Save and continue").click()


def expect_signed_in(page: Page) -> None:
    from playwright.sync_api import expect

    expect(page.get_by_role("heading", name="Dashboard")).to_be_visible()


def expect_signed_out(page: Page) -> None:
    from playwright.sync_api import expect

    expect(page.get_by_role("tablist", name="Account")).to_be_visible()


def open_menu_item(page: Page, name: str) -> None:
    page.get_by_role("button", name="Account menu").click()
    page.get_by_role("menuitem", name=name).click()


def log_out(page: Page) -> None:
    open_menu_item(page, "Log out")
    expect_signed_out(page)


def tiles(page: Page) -> Locator:
    return page.get_by_label("Choose an account").get_by_role("button")


def sign_in(page: Page, username: str = USERNAME, password: str = PASSWORD) -> None:
    """Sign in from a profile tile, or the username field when there are too many tiles."""
    from playwright.sync_api import expect

    expect(page.get_by_role("heading", name="Welcome back")).to_be_visible()
    if page.get_by_label("Username").count():
        page.get_by_label("Username").fill(username)
    else:
        tiles(page).filter(has_text=username).click()
    password_field(page).fill(password)
    page.get_by_role("button", name="Continue").click()


def add_account(page: Page, username: str) -> None:
    """From the sign-in screen, create another account and answer its questions."""
    page.get_by_role("tab", name="Create account").click()
    fill_credentials(page, username)
    fill_answers(page)
    save_answers(page)
    expect_signed_in(page)


def create_account(page: Page) -> None:
    """Create the first account and answer its security questions."""
    fill_credentials(page)
    fill_answers(page)
    save_answers(page)
    expect_signed_in(page)
