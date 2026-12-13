"""Index comparison, which is part of Pro."""

from pydantic import BaseModel, Field


class BenchmarkStatusResponse(BaseModel):
    available: bool = Field(description="Whether a holding, pie or account may use an index.")
