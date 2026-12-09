"""Models for ``/api/v1/auth``."""

from typing import Annotated

from pydantic import BaseModel, Field

from equicast_api._schemas._v1._users._users import UserResponse


class ProfileTile(BaseModel):
    username: str = Field(examples=["ada"])
    picture: str | None = Field(default=None, description="Profile picture as a data URL.")


class AuthStatusResponse(BaseModel):
    registered: bool = Field(description="Whether an account exists yet.")
    usernames: list[str] = Field(
        description="Usernames of the existing accounts, oldest first.", examples=[["ada"]]
    )
    profiles: list[ProfileTile] = Field(
        default_factory=list,
        description="The same accounts with their pictures, for the sign-in tiles.",
    )


class Credentials(BaseModel):
    username: str = Field(max_length=100, examples=["ada"])
    password: str = Field(max_length=200)


class LoginResponse(BaseModel):
    token: str = Field(
        description="Send as `Authorization: Bearer <token>` on every user route.",
        examples=["q1w2e3r4t5y6u7i8o9p0"],
    )
    user: UserResponse


class RecoveryChoice(BaseModel):
    question: int = Field(ge=0, le=4, description="Position of the chosen question in its set.")
    answer: str = Field(max_length=100, description="The answer; case is ignored.")


class Registration(Credentials):
    recovery: list[RecoveryChoice] | None = Field(
        default=None,
        min_length=3,
        max_length=3,
        description="One security question and answer from each of the 3 sets.",
    )


class RecoveryQuestionsResponse(BaseModel):
    sets: list[list[str]] = Field(description="The 3 sets of security questions to choose from.")


class RecoveryPromptResponse(BaseModel):
    questions: list[str] = Field(description="The 3 questions the account chose, in set order.")


class RecoveryCheck(BaseModel):
    username: str = Field(max_length=100, examples=["ada"])
    answers: list[Annotated[str, Field(max_length=100)]] = Field(
        min_length=3, max_length=3, description="The answers, in the order of the questions."
    )


class PasswordReset(RecoveryCheck):
    new_password: str = Field(max_length=200)
