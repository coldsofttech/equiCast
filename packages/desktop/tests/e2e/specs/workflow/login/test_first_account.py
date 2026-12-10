"""Login workflow: the first account."""

from __future__ import annotations

import itertools
from typing import TYPE_CHECKING

import pytest

from tests.e2e.data import load
from tests.e2e.flows.account import (
    PASSWORD,
    USERNAME,
    answer,
    expect_questions,
    expect_signed_in,
    expect_signed_out,
    fill_answers,
    fill_credentials,
    log_out,
    password_field,
    question,
    save_answers,
    sign_in,
)
from tests.e2e.flows.first_run import SCREENS
from tests.e2e.flows.layout import at_screen, box
from tests.e2e.flows.validation import is_invalid

if TYPE_CHECKING:
    from tests.e2e.fixtures.app import _App

_ACCOUNTS = load("accounts")

pytestmark = pytest.mark.e2e


def test_first_screen_with_no_users(app: _App) -> None:
    """With no users, the Create your account screen is shown."""
    from playwright.sync_api import expect

    expect(app.page.get_by_role("heading", name="Create your account")).to_be_visible()


def test_account_is_saved_before_the_questions(app: _App) -> None:
    """A username and password create the account, and security questions are asked."""
    fill_credentials(app.page)

    expect_questions(app.page)


@pytest.mark.parametrize("screen", list(SCREENS))
def test_questions_layout(app: _App, screen: str) -> None:
    """The security questions do not overlap, and can all be reached."""
    page = app.page
    width, height = SCREENS[screen]
    fields = [field(page, n) for n in (1, 2, 3) for field in (question, answer)]
    controls = [*fields, page.get_by_role("button", name="Save and continue")]

    with at_screen(page, screen):
        expect_questions(page)
        # Read all positions at one scroll position, so that they can be compared.
        boxes = [box(control) for control in controls]
        for first, second in itertools.combinations(boxes, 2):
            assert (
                first["x"] + first["width"] <= second["x"]
                or second["x"] + second["width"] <= first["x"]
                or first["y"] + first["height"] <= second["y"]
                or second["y"] + second["height"] <= first["y"]
            )
        for control in controls:
            control.scroll_into_view_if_needed()
            shown = box(control)
            assert 0 <= shown["x"] <= width - shown["width"]
            assert 0 <= shown["y"] <= height - shown["height"]


@pytest.mark.parametrize("number", [1, 2, 3], ids=["first", "second", "third"])
def test_every_answer_is_required(app: _App, number: int) -> None:
    """Every security question needs an answer."""
    from playwright.sync_api import expect

    fill_answers(app.page)
    answer(app.page, number).fill("")

    save_answers(app.page)

    assert is_invalid(answer(app.page, number))
    expect(question(app.page, 1)).to_be_visible()


def test_blank_answers_show_an_error(app: _App) -> None:
    """Answers of only spaces show an error, and the questions are still asked."""
    from playwright.sync_api import expect

    fill_answers(app.page, tuple(_ACCOUNTS["blank_answers"]))
    save_answers(app.page)

    expect(app.page.get_by_role("alert")).to_be_visible()
    app.page.reload()
    sign_in(app.page)
    expect_questions(app.page)


def test_questions_are_asked_after_reopening(app: _App) -> None:
    """Closing the app without answering, then logging in, asks for the questions again."""
    for _ in range(2):
        app.restart()
        sign_in(app.page)
        expect_questions(app.page)


def test_answering_the_questions_opens_the_app(app: _App) -> None:
    """Answering the security questions opens the dashboard."""
    fill_answers(app.page)
    save_answers(app.page)

    expect_signed_in(app.page)


def test_reload_returns_to_sign_in(app: _App) -> None:
    """A reload returns to the sign-in screen."""
    app.page.reload()

    expect_signed_out(app.page)


def test_log_out(app: _App) -> None:
    """You can log out, and stay logged out after a reload."""
    sign_in(app.page)
    expect_signed_in(app.page)

    log_out(app.page)
    app.page.reload()

    expect_signed_out(app.page)


def test_wrong_password_is_refused(app: _App) -> None:
    """A wrong password is refused."""
    from playwright.sync_api import expect

    sign_in(app.page, USERNAME, "not-the-password")

    expect(app.page.get_by_role("alert")).to_contain_text("invalid username or password")


def test_right_password_signs_in_from_the_tile(app: _App) -> None:
    """The right password signs you in from the profile tile."""
    password_field(app.page).fill(PASSWORD)
    app.page.get_by_role("button", name="Continue").click()

    expect_signed_in(app.page)
    log_out(app.page)
