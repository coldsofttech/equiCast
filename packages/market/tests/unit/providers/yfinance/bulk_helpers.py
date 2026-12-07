"""Builders for the answers the bulk loader tests script."""

from datetime import UTC, datetime
from typing import Any


class YFRateLimitError(Exception):
    """Same class name as the one yfinance raises."""


def _summary(**modules: Any) -> dict[str, Any]:
    return {"quoteSummary": {"result": [modules]}}


def _stamp(year: int, month: int, day: int) -> int:
    return int(datetime(year, month, day, 14, tzinfo=UTC).timestamp())


def _chart(
    stamps: list[int],
    close: list[Any],
    *,
    open_: list[Any] | None = None,
    high: list[Any] | None = None,
    low: list[Any] | None = None,
    volume: list[Any] | None = None,
    adjclose: list[Any] | None = None,
) -> dict[str, Any]:
    quote = {"close": close, "open": open_, "high": high, "low": low, "volume": volume}
    indicators: dict[str, Any] = {"quote": [quote]}
    if adjclose is not None:
        indicators["adjclose"] = [{"adjclose": adjclose}]
    return {"chart": {"result": [{"timestamp": stamps, "indicators": indicators}]}}
