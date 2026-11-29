"""Models for ``/api/v1/auth``."""

from pydantic import BaseModel, Field


class AuthStatusResponse(BaseModel):
    registered: bool = Field(description="Whether an account exists yet.")
    usernames: list[str] = Field(
        description="Usernames of the existing accounts, oldest first.", examples=[["ada"]]
    )


class Credentials(BaseModel):
    username: str = Field(max_length=100, examples=["ada"])
    password: str = Field(max_length=200)
