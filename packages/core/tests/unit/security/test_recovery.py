from __future__ import annotations

import pytest

from equicast import _security as security
from equicast._config import _catalog as catalog
from equicast._security._passwords import hash_password
from equicast._security._recovery import (
    QUESTION_SETS,
    _normalize_answer,
    check_choices,
    hash_answer,
    verify_answer,
)
from equicast.errors import ValidationError

MAX_ANSWER_LENGTH = catalog._section("security_answer", catalog._USERS)["max_length"]
GOOD = [(0, "Tom and Jerry"), (1, "Springfield"), (2, "Rex")]


def test_the_package_exports_the_functions() -> None:
    assert security.QUESTION_SETS is QUESTION_SETS
    assert security.check_choices is check_choices
    assert security.hash_answer is hash_answer
    assert security.verify_answer is verify_answer


# --- the questions ------------------------------------------------------------------------------


def test_there_are_three_sets_of_five_questions() -> None:
    assert len(QUESTION_SETS) == 3
    assert [len(questions) for questions in QUESTION_SETS] == [5, 5, 5]


def test_questions_are_unique_non_empty_text() -> None:
    every = [question for questions in QUESTION_SETS for question in questions]
    assert len(set(every)) == len(every)
    assert all(isinstance(q, str) and q.endswith("?") for q in every)


def test_the_sets_are_immutable_tuples() -> None:
    assert isinstance(QUESTION_SETS, tuple)
    assert all(isinstance(questions, tuple) for questions in QUESTION_SETS)


def test_the_first_question_of_each_set_is_stable() -> None:
    # Stored answers refer to a question by its position, so existing positions must not move.
    assert (
        QUESTION_SETS[0][0] == "What was the name of your favourite childhood cartoon or TV show?"
    )
    assert (
        QUESTION_SETS[1][0] == "What was the name of the neighbourhood or village you grew up in?"
    )
    assert QUESTION_SETS[2][0] == "What was the name of your first pet?"


def test_the_longest_answer_is_a_hundred_characters() -> None:
    assert MAX_ANSWER_LENGTH == 100


# --- normalize_answer ---------------------------------------------------------------------------


@pytest.mark.parametrize(
    ("answer", "expected"),
    [
        ("Rex", "rex"),
        ("  Rex  ", "rex"),
        ("\tREX\n", "rex"),
        ("Tom and Jerry", "tom and jerry"),
        ("Tom  and Jerry", "tom  and jerry"),
        ("Rex!", "rex!"),
        ("", ""),
        ("   ", ""),
        ("STRASSE", "strasse"),
        ("Straße", "strasse"),
    ],
)
def test_normalize_answer(answer: str, expected: str) -> None:
    assert _normalize_answer(answer) == expected


def test_normalizing_twice_changes_nothing() -> None:
    once = _normalize_answer("  Straße  ")
    assert _normalize_answer(once) == once


# --- check_choices ------------------------------------------------------------------------------


def test_one_valid_answer_per_set_is_accepted() -> None:
    assert check_choices(GOOD) is None  # type: ignore[func-returns-value]


def test_every_position_in_every_set_is_accepted() -> None:
    for position in range(5):
        check_choices([(position, "a"), (position, "b"), (position, "c")])


@pytest.mark.parametrize("count", [0, 1, 2, 4, 5])
def test_the_wrong_number_of_choices_is_refused(count: int) -> None:
    with pytest.raises(ValidationError, match="answer exactly 3 security questions"):
        check_choices([(0, "a")] * count)


@pytest.mark.parametrize("question", [-1, 5, 99])
def test_an_unknown_question_is_refused_in_each_set(question: int) -> None:
    for index in range(3):
        choices = list(GOOD)
        choices[index] = (question, "answer")
        with pytest.raises(ValidationError, match="unknown security question"):
            check_choices(choices)


@pytest.mark.parametrize("answer", ["", " ", "   ", "\t\n"])
def test_an_empty_answer_is_refused(answer: str) -> None:
    with pytest.raises(ValidationError, match="must not be empty"):
        check_choices([(0, "a"), (1, answer), (2, "c")])


def test_the_longest_answer_is_accepted_and_one_more_is_refused() -> None:
    check_choices([(0, "a"), (1, "b"), (2, "x" * MAX_ANSWER_LENGTH)])
    with pytest.raises(ValidationError, match="at most 100 characters"):
        check_choices([(0, "a"), (1, "b"), (2, "x" * (MAX_ANSWER_LENGTH + 1))])


def test_the_length_limit_counts_the_raw_answer_including_spaces() -> None:
    padded = " " + "x" * MAX_ANSWER_LENGTH
    with pytest.raises(ValidationError, match="at most 100"):
        check_choices([(0, "a"), (1, "b"), (2, padded)])


def test_the_question_is_checked_before_the_answer() -> None:
    with pytest.raises(ValidationError, match="unknown security question"):
        check_choices([(9, ""), *GOOD[1:]])


def test_the_first_bad_choice_is_reported() -> None:
    with pytest.raises(ValidationError, match="unknown security question"):
        check_choices([(0, "a"), (7, "b"), (2, "")])


def test_choices_are_not_changed() -> None:
    choices = [(0, " A "), (1, "b"), (2, "c")]
    check_choices(choices)
    assert choices == [(0, " A "), (1, "b"), (2, "c")]


# --- hash_answer --------------------------------------------------------------------------------


def test_hash_answer_gives_a_salt_and_a_hash() -> None:
    salt, hashed = hash_answer("Tom and Jerry")
    assert isinstance(salt, bytes)
    assert isinstance(hashed, bytes)
    assert len(salt) == 16
    assert hashed


def test_each_hash_gets_a_new_salt() -> None:
    (salt_a, hash_a), (salt_b, hash_b) = hash_answer("Rex"), hash_answer("Rex")
    assert salt_a != salt_b
    assert hash_a != hash_b


def test_the_hash_is_of_the_normalized_answer() -> None:
    salt, hashed = hash_answer("  REX ")
    assert hashed == hash_password("rex", salt)


def test_the_hash_does_not_contain_the_answer() -> None:
    assert b"rex" not in hash_answer("Rex")[1]


# --- verify_answer ------------------------------------------------------------------------------


def test_the_same_answer_verifies() -> None:
    salt, hashed = hash_answer("Tom and Jerry")
    assert verify_answer("Tom and Jerry", salt, hashed) is True


@pytest.mark.parametrize(
    "attempt", ["tom and jerry", "TOM AND JERRY", "  Tom and Jerry  ", "\tTom and Jerry\n"]
)
def test_case_and_surrounding_spaces_are_ignored(attempt: str) -> None:
    salt, hashed = hash_answer("Tom and Jerry")
    assert verify_answer(attempt, salt, hashed) is True


@pytest.mark.parametrize(
    "attempt", ["Tom & Jerry", "Tom  and Jerry", "Tom and Jerry!", "Tom and", "", "Jerry and Tom"]
)
def test_inner_spaces_punctuation_and_other_words_must_match(attempt: str) -> None:
    salt, hashed = hash_answer("Tom and Jerry")
    assert verify_answer(attempt, salt, hashed) is False


def test_the_wrong_salt_does_not_verify() -> None:
    _, hashed = hash_answer("Rex")
    assert verify_answer("Rex", b"\x00" * 16, hashed) is False


def test_an_answer_verifies_against_its_own_hash_only() -> None:
    salt_a, hash_a = hash_answer("Rex")
    salt_b, hash_b = hash_answer("Fido")
    assert verify_answer("Rex", salt_a, hash_a) is True
    assert verify_answer("Rex", salt_b, hash_b) is False
    assert verify_answer("Fido", salt_a, hash_a) is False


def test_verify_returns_a_real_bool() -> None:
    salt, hashed = hash_answer("Rex")
    assert type(verify_answer("Rex", salt, hashed)) is bool
    assert type(verify_answer("nope", salt, hashed)) is bool


def test_an_answer_hashed_with_case_differences_still_matches() -> None:
    salt, hashed = hash_answer("Straße")
    assert verify_answer("STRASSE", salt, hashed) is True


def test_the_module_reuses_the_password_hashing(monkeypatch: pytest.MonkeyPatch) -> None:
    from equicast._security import _passwords as passwords

    monkeypatch.setattr(passwords, "new_salt", lambda: b"" * 16)
    salt, hashed = hash_answer("Rex")
    assert hashed == hash_password("rex", salt)
