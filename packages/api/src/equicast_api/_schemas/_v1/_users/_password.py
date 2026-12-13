"""Models for the password of ``/api/v1/users``."""

from pydantic import BaseModel, Field


class PasswordChange(BaseModel):
    current_password: str = Field(max_length=200, description="The current account password.")
    new_password: str = Field(max_length=200, description="The new account password.")
