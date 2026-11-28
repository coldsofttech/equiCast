"""Models for ``/api/v1/whoami``."""

from pydantic import BaseModel, Field


class WhoAmIResponse(BaseModel):
    subject: str = Field(description="Identity of the caller.")
    method: str = Field(description="How the caller was authenticated.")
