"""Models for ``/api/v1/logs``."""

from typing import Literal

from pydantic import BaseModel, Field

MAX_MESSAGE = 2_000
MAX_STACK = 8_000
MAX_SOURCE = 200


class LogEntryRequest(BaseModel):
    level: Literal["WARNING", "ERROR", "CRITICAL"] = Field(
        description="Only WARNING and above are accepted."
    )
    message: str = Field(min_length=1, max_length=MAX_MESSAGE)
    source: str | None = Field(
        default=None, max_length=MAX_SOURCE, description="Where it happened, such as a component."
    )
    stack: str | None = Field(default=None, max_length=MAX_STACK)


class LogLevelResponse(BaseModel):
    level: Literal["WARNING", "INFO", "DEBUG"]
    levels: list[str] = Field(description="The levels that can be chosen.")


class LogLevelRequest(BaseModel):
    level: Literal["WARNING", "INFO", "DEBUG"]
