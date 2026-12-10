"""The forgotten password screen."""

from __future__ import annotations

from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from playwright.sync_api import Page


def verify_answers(page: Page, answers: tuple[str, ...]) -> None:
    fields = page.get_by_role("main").locator("form input[type=text]")
    for number, text in enumerate(answers):
        fields.nth(number).fill(text)
    page.get_by_role("button", name="Verify answers").click()


def reset_password(page: Page, password: str, confirm: str) -> None:
    page.get_by_label("New password", exact=True).fill(password)
    page.get_by_label("Confirm new password").first.fill(confirm)
    page.get_by_role("button", name="Reset password").click()
