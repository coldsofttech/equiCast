"""Server-Timing for the account endpoints, so a slow load can be broken down by phase."""

from __future__ import annotations

import logging
import time
from contextlib import contextmanager
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from collections.abc import Iterator

    from fastapi import Response

_logger = logging.getLogger(__name__)


class _Timings:
    """The time each phase of one request took, in milliseconds."""

    def __init__(self) -> None:
        self._items: list[tuple[str, float]] = []

    @contextmanager
    def measure(self, name: str) -> Iterator[None]:
        """Time the block under ``name``, even if it raises."""
        start = time.perf_counter()
        try:
            yield
        finally:
            self._items.append((name, (time.perf_counter() - start) * 1000))

    def apply(self, response: Response, label: str) -> None:
        """Send the phases in the ``Server-Timing`` header and write them to the log."""
        header = ", ".join(f"{name};dur={ms:.1f}" for name, ms in self._items)
        response.headers["Server-Timing"] = header
        _logger.info("%s: %s", label, header)
