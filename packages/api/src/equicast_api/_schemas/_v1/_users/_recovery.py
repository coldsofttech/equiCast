"""Models for the account recovery of ``/api/v1/users``."""

from pydantic import BaseModel, Field

from equicast_api._schemas._v1._auth import RecoveryChoice


class RecoveryUpdate(BaseModel):
    recovery: list[RecoveryChoice] = Field(
        min_length=3,
        max_length=3,
        description="One security question and answer from each of the 3 sets.",
    )


class RecoveryStatusResponse(BaseModel):
    questions: list[int] = Field(
        description="Position of the question chosen in each set; empty if none were set."
    )
