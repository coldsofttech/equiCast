"""Models for ``/api/v1/auth``."""

from pydantic import BaseModel, Field


class AuthStatusResponse(BaseModel):
    registered: bool = Field(description="Whether an account exists yet.")


class Credentials(BaseModel):
    username: str = Field(max_length=100, examples=["ada"])
    password: str = Field(max_length=200)


class UserResponse(BaseModel):
    id: int
    username: str
    first_name: str = ""
    last_name: str = ""
    picture: str | None = Field(default=None, description="Profile picture as a data URL.")


class ProfileUpdate(BaseModel):
    username: str = Field(max_length=100)
    first_name: str = Field(default="", max_length=100)
    last_name: str = Field(default="", max_length=100)
    picture: str | None = Field(
        default=None, max_length=1_500_000, description="Profile picture as a data URL, or null."
    )
