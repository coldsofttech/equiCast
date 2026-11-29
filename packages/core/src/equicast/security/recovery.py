"""Security questions used to reset a forgotten password."""

from equicast.errors import ValidationError
from equicast.security.passwords import hash_password, new_salt, verify_password

MAX_ANSWER_LENGTH = 100

# One list per set; a user picks one question from each. Stored answers refer to a question by
# its position, so append to a list rather than reordering it.
QUESTION_SETS: tuple[tuple[str, ...], ...] = (
    (
        "What was the name of your favourite childhood cartoon or TV show?",
        "What was the name of your first video game or game console?",
        "What was your favourite subject in school?",
        "What was the title of the first book you remember loving?",
        "What was your favourite childhood snack or dish?",
    ),
    (
        "What was the name of the neighbourhood or village you grew up in?",
        "What was the make and model of your first car or bike?",
        "In which city or town did your parents meet?",
        "What was the name of your first school?",
        "What was the name of the first company you worked for?",
    ),
    (
        "What was the name of your first pet?",
        "What was the first song or album you bought?",
        "What was the model of your first mobile phone?",
        "What was the first sport you played?",
        "What was the first musical instrument you tried to play?",
    ),
)


def normalize_answer(answer: str) -> str:
    """Ignore case and the spaces at either end; punctuation and inner spaces must match."""
    return answer.strip().casefold()


def check_choices(choices: list[tuple[int, str]]) -> None:
    """Raise ``ValidationError`` unless there is one valid question and answer per set."""
    if len(choices) != len(QUESTION_SETS):
        raise ValidationError(f"answer exactly {len(QUESTION_SETS)} security questions")
    for (question, answer), questions in zip(choices, QUESTION_SETS, strict=True):
        if not 0 <= question < len(questions):
            raise ValidationError("unknown security question")
        if not normalize_answer(answer):
            raise ValidationError("security answers must not be empty")
        if len(answer) > MAX_ANSWER_LENGTH:
            raise ValidationError(f"security answers must be at most {MAX_ANSWER_LENGTH} characters")


def hash_answer(answer: str) -> tuple[bytes, bytes]:
    """Return a fresh ``(salt, hash)`` of an answer."""
    salt = new_salt()
    return salt, hash_password(normalize_answer(answer), salt)


def verify_answer(answer: str, salt: bytes, expected: bytes) -> bool:
    """Return whether ``answer`` matches the stored hash."""
    return verify_password(normalize_answer(answer), salt, expected)
