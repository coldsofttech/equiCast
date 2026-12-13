"""The Pro heatmap figures of a set of holdings."""

from pydantic import BaseModel, Field


class HeatmapRequest(BaseModel):
    symbols: list[str] = Field(min_length=1, max_length=200, description="Tickers held.")


class HeatmapInsight(BaseModel):
    fund: bool = Field(description="Whether this is a fund or ETF.")
    sector: str = Field(description="Sector, empty when unknown.")
    industry: str = Field(description="Industry, empty when unknown.")
    risk_level: int | None = Field(description="Risk level from 1 to 7.")
    day: float | None = Field(description="Price return over the last trading day, in %.")
    month: float | None = Field(description="Price return over the last month, in %.")
    year: float | None = Field(description="Price return over the last year, in %.")


class HeatmapResponse(BaseModel):
    items: dict[str, HeatmapInsight] = Field(description="Figures by ticker.")
