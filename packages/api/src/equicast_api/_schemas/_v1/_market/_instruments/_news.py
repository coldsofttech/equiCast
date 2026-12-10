"""Recent news."""

from datetime import datetime

from pydantic import BaseModel, Field


class NewsArticleResponse(BaseModel):
    title: str = Field(max_length=500, examples=["Apple unveils new iPhone"])
    publisher: str = Field(default="", max_length=200, examples=["Reuters"])
    url: str = Field(max_length=2000, description="Link to the full article.")
    published: datetime = Field(description="When the article was published, in UTC.")
    summary: str = Field(default="", max_length=2000)
    image: str = Field(default="", max_length=2000, description="Thumbnail URL, empty if none.")


class NewsResponse(BaseModel):
    articles: list[NewsArticleResponse] = Field(description="Newest first.")
