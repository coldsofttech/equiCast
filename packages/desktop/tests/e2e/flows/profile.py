"""The Profile page and its four cards."""

from __future__ import annotations

from typing import TYPE_CHECKING

from tests.e2e.flows.account import answer, open_menu_item
from tests.e2e.flows.search import go_to

if TYPE_CHECKING:
    from playwright.sync_api import Locator, Page


def expect_profile(page: Page) -> None:
    from playwright.sync_api import expect

    expect(page.get_by_role("heading", name="Your profile")).to_be_visible()


def open_profile(page: Page) -> None:
    open_menu_item(page, "Profile")
    expect_profile(page)


def revisit_profile(page: Page) -> None:
    """Leave Profile and come back, so that it shows only what was saved."""
    from playwright.sync_api import expect

    go_to(page, "/dashboard")
    expect(page.get_by_role("heading", name="Dashboard")).to_be_visible()
    go_to(page, "/profile")
    expect_profile(page)


def expect_in_app(page: Page) -> None:
    """Signed in, whichever page is showing."""
    from playwright.sync_api import expect

    expect(page.get_by_role("button", name="Account menu")).to_be_visible()


def details_card(page: Page) -> Locator:
    # The only card without a title to name it by.
    return page.locator("form").filter(has=page.get_by_role("button", name="Save changes"))


def password_card(page: Page) -> Locator:
    return page.get_by_role("form", name="Change password")


def questions_card(page: Page) -> Locator:
    return page.get_by_role("form", name="Security questions")


def delete_card(page: Page) -> Locator:
    return page.get_by_role("form", name="Delete account")


def save_details(page: Page) -> None:
    details_card(page).get_by_role("button", name="Save changes").click()


def expect_details_saved(page: Page) -> None:
    from playwright.sync_api import expect

    expect(details_card(page).get_by_role("status")).to_have_text("Saved")


def submit_password(page: Page, current: str, new: str, confirm: str) -> None:
    card = password_card(page)
    card.get_by_label("Current password", exact=True).fill(current)
    card.get_by_label("New password", exact=True).fill(new)
    card.get_by_label("Confirm new password", exact=True).fill(confirm)
    card.get_by_role("button", name="Update password").click()


def expect_password_updated(page: Page) -> None:
    from playwright.sync_api import expect

    expect(password_card(page).get_by_role("status")).to_have_text("Password updated")


def expect_questions_loaded(page: Page) -> None:
    """Wait for the saved questions, which would otherwise replace what is typed."""
    from playwright.sync_api import expect

    expect(questions_card(page)).to_contain_text("Your questions are set.")
    expect(answer(page, 1)).to_be_visible()


def save_questions(page: Page, answers: tuple[str, ...]) -> None:
    expect_questions_loaded(page)
    for number, text in enumerate(answers, start=1):
        answer(page, number).fill(text)
    questions_card(page).get_by_role("button", name="Save questions").click()


def expect_questions_saved(page: Page) -> None:
    from playwright.sync_api import expect

    status = questions_card(page).get_by_role("status")
    expect(status).to_have_text("Security questions saved")


def ask_to_delete(page: Page, password: str) -> None:
    """Open Profile, choose Delete account and type the password."""
    open_profile(page)
    delete_card(page).get_by_role("button", name="Delete account").click()
    delete_card(page).get_by_label("Enter your password to confirm").first.fill(password)


def confirm_delete(page: Page) -> None:
    delete_card(page).get_by_role("button", name="Delete my account").click()
