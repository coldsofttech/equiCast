"""NewsArticle model."""

from dataclasses import dataclass
from datetime import datetime


@dataclass(frozen=True)
class NewsArticle:
    """A news article about a security; the summary and image may be missing."""

    title: str
    publisher: str
    url: str
    published: datetime
    summary: str = ""
    image: str = ""
