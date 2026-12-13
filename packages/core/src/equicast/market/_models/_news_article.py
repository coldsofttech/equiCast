"""NewsArticle model."""

from __future__ import annotations

from dataclasses import dataclass
from typing import TYPE_CHECKING

if TYPE_CHECKING:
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
