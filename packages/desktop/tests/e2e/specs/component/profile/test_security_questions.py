"""Security questions.

The questions card.
"""

from __future__ import annotations

from typing import TYPE_CHECKING

import pytest

from tests.e2e.data import load
from tests.e2e.flows.account import ANSWERS, answer, question
from tests.e2e.flows.profile import (
    expect_questions_loaded,
    expect_questions_saved,
    questions_card,
    revisit_profile,
    save_questions,
)
from tests.e2e.flows.validation import is_invalid

if TYPE_CHECKING:
    from playwright.sync_api import Page

pytestmark = pytest.mark.e2e

_NEW_ANSWERS = tuple(load("accounts")["new_answers"])


def test_saved_questions_load_without_answers(page: Page) -> None:
    """The chosen questions are shown again, and the answers are not."""
    from playwright.sync_api import expect

    expect_questions_loaded(page)
    question(page, 1).select_option(index=1)
    save_questions(page, _NEW_ANSWERS)
    expect_questions_saved(page)

    revisit_profile(page)

    expect_questions_loaded(page)
    expect(question(page, 1)).to_have_value("1")
    expect(answer(page, 1)).to_have_value("")


def test_saved_message_clears_on_the_next_edit(page: Page) -> None:
    """The saved message goes away when an answer is edited."""
    from playwright.sync_api import expect

    save_questions(page, ANSWERS)
    expect_questions_saved(page)

    answer(page, 1).fill(_NEW_ANSWERS[0])

    expect(questions_card(page).get_by_role("status")).to_be_hidden()


@pytest.mark.parametrize("number", [1, 2, 3])
def test_every_answer_is_required(page: Page, number: int) -> None:
    """Every answer is required."""
    from playwright.sync_api import expect

    answers = tuple("" if n == number else text for n, text in enumerate(ANSWERS, start=1))
    save_questions(page, answers)

    assert is_invalid(answer(page, number))
    expect(questions_card(page).get_by_role("status")).to_be_hidden()
