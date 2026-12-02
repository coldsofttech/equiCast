"""Security questions used to reset a forgotten password."""

from equicast.config import catalog

# One tuple per set; a user picks one question from each. Stored answers refer to a question by
# its position, so append to the list in ``users.core.toml`` rather than reordering it.
QUESTION_SETS: tuple[tuple[str, ...], ...] = tuple(
    tuple(questions) for questions in catalog.section("question_sets", catalog.USERS)["sets"]
)


def normalize_answer(answer: str) -> str:
    """Ignore case and the spaces at either end; punctuation and inner spaces must match."""
    return answer.strip().casefold()


def check_choices(choices: list[tuple[int, str]]) -> None:
    """Raise ``ValidationError`` unless there is one valid question and answer per set."""
    from equicast.errors import ValidationError

    max_length: int = catalog.section("security_answer", catalog.USERS)["max_length"]
    if len(choices) != len(QUESTION_SETS):
        raise ValidationError(f"answer exactly {len(QUESTION_SETS)} security questions")
    for (question, answer), questions in zip(choices, QUESTION_SETS, strict=True):
        if not 0 <= question < len(questions):
            raise ValidationError("unknown security question")
        if not normalize_answer(answer):
            raise ValidationError("security answers must not be empty")
        if len(answer) > max_length:
            raise ValidationError(f"security answers must be at most {max_length} characters")


def hash_answer(answer: str) -> tuple[bytes, bytes]:
    """Return a fresh ``(salt, hash)`` of an answer."""
    from equicast.security.passwords import hash_password, new_salt

    salt = new_salt()
    return salt, hash_password(normalize_answer(answer), salt)


def verify_answer(answer: str, salt: bytes, expected: bytes) -> bool:
    """Return whether ``answer`` matches the stored hash."""
    from equicast.security.passwords import verify_password

    return verify_password(normalize_answer(answer), salt, expected)
