"""Request and response models. They define the API contract in the OpenAPI document."""

from typing import Literal

from pydantic import BaseModel, Field


class HealthResponse(BaseModel):
    status: Literal["ok"] = "ok"


class ReadyResponse(BaseModel):
    status: Literal["ready"] = "ready"
    version: str = Field(description="Version of the running service.")


class WhoAmIResponse(BaseModel):
    subject: str = Field(description="Identity of the caller.")
    method: str = Field(description="How the caller was authenticated.")


class AuthStatusResponse(BaseModel):
    registered: bool = Field(description="Whether an account exists yet.")


class Credentials(BaseModel):
    username: str = Field(max_length=100, examples=["ada"])
    password: str = Field(max_length=200)


class UserResponse(BaseModel):
    id: int
    username: str
