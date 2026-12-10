import pytest
from pydantic import ValidationError

from equicast_api._schemas._v1 import (
    AuthStatusResponse,
    Credentials,
    PasswordReset,
    ProfileTile,
    RecoveryCheck,
    RecoveryChoice,
    RecoveryPromptResponse,
    RecoveryQuestionsResponse,
    Registration,
)

CHOICES = [
    {"question": 0, "answer": "a"},
    {"question": 1, "answer": "b"},
    {"question": 4, "answer": "c"},
]


def test_a_profile_tile_may_have_no_picture() -> None:
    assert ProfileTile(username="ada").model_dump() == {"username": "ada", "picture": None}


def test_the_status_lists_usernames_and_profiles() -> None:
    body = AuthStatusResponse(registered=True, usernames=["ada"])
    assert body.profiles == []
    with pytest.raises(ValidationError):
        AuthStatusResponse(usernames=[])  # type: ignore[call-arg]


def test_the_profiles_default_is_not_shared() -> None:
    first, second = (
        AuthStatusResponse(registered=False, usernames=[]),
        AuthStatusResponse(registered=False, usernames=[]),
    )
    first.profiles.append(ProfileTile(username="x"))
    assert second.profiles == []


# --- credentials --------------------------------------------------------------------------------


def test_credentials() -> None:
    assert Credentials(username="ada", password="secret").model_dump() == {
        "username": "ada",
        "password": "secret",
    }


@pytest.mark.parametrize(("field", "limit"), [("username", 100), ("password", 200)])
def test_credentials_are_limited(field: str, limit: int) -> None:
    base = {"username": "u", "password": "p"}
    Credentials(**{**base, field: "x" * limit})
    with pytest.raises(ValidationError):
        Credentials(**{**base, field: "x" * (limit + 1)})


@pytest.mark.parametrize("data", [{}, {"username": "u"}, {"password": "p"}])
def test_credentials_need_both_fields(data: dict[str, str]) -> None:
    with pytest.raises(ValidationError):
        Credentials(**data)


# --- security answers ---------------------------------------------------------------------------


@pytest.mark.parametrize("question", [0, 2, 4])
def test_a_choice_accepts_positions_zero_to_four(question: int) -> None:
    assert RecoveryChoice(question=question, answer="a").question == question


@pytest.mark.parametrize("question", [-1, 5, 99])
def test_a_choice_refuses_other_positions(question: int) -> None:
    with pytest.raises(ValidationError):
        RecoveryChoice(question=question, answer="a")


def test_a_choice_limits_the_answer_to_a_hundred_characters() -> None:
    RecoveryChoice(question=0, answer="a" * 100)
    with pytest.raises(ValidationError):
        RecoveryChoice(question=0, answer="a" * 101)


# --- registration -------------------------------------------------------------------------------


def test_registration_extends_the_credentials() -> None:
    assert issubclass(Registration, Credentials)


def test_registration_without_answers() -> None:
    assert Registration(username="u", password="p").recovery is None


def test_registration_with_three_answers() -> None:
    body = Registration(username="u", password="p", recovery=CHOICES)  # type: ignore[arg-type]
    assert [c.question for c in body.recovery or []] == [0, 1, 4]


@pytest.mark.parametrize("count", [0, 1, 2, 4])
def test_registration_needs_exactly_three_answers(count: int) -> None:
    with pytest.raises(ValidationError):
        Registration(username="u", password="p", recovery=[CHOICES[0]] * count)  # type: ignore[list-item]


# --- questions ----------------------------------------------------------------------------------


def test_the_question_sets_and_the_prompt() -> None:
    assert RecoveryQuestionsResponse(sets=[["a"], ["b"], ["c"]]).sets == [["a"], ["b"], ["c"]]
    assert RecoveryPromptResponse(questions=["q1", "q2", "q3"]).questions == ["q1", "q2", "q3"]


def test_a_recovery_check_needs_three_short_answers() -> None:
    assert RecoveryCheck(username="u", answers=["a", "b", "c"]).answers == ["a", "b", "c"]
    for answers in ([], ["a", "b"], ["a", "b", "c", "d"], ["a", "b", "x" * 101]):
        with pytest.raises(ValidationError):
            RecoveryCheck(username="u", answers=answers)


def test_a_password_reset_adds_a_new_password() -> None:
    assert issubclass(PasswordReset, RecoveryCheck)
    body = PasswordReset(username="u", answers=["a", "b", "c"], new_password="n" * 200)
    assert len(body.new_password) == 200
    with pytest.raises(ValidationError):
        PasswordReset(username="u", answers=["a", "b", "c"], new_password="n" * 201)
    with pytest.raises(ValidationError):
        PasswordReset(username="u", answers=["a", "b", "c"])  # type: ignore[call-arg]
