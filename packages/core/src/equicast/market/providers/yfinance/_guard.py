"""One place that turns any failure of a Yahoo Finance call into the package's own error."""

from __future__ import annotations

from contextlib import contextmanager
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from collections.abc import Iterator


@contextmanager
def _vendor_call(message: str) -> Iterator[None]:
    """Run a Yahoo Finance call; any failure inside is raised as a ``MarketDataError``.

    Raises:
        MarketDataError: With ``message``, chained to the original failure.
    """
    try:
        yield
    except Exception as exc:
        from equicast.errors import MarketDataError

        raise MarketDataError(message) from exc


def _lookup_errors() -> tuple[type[BaseException], ...]:
    """The errors a Yahoo Finance lookup can raise for a symbol it cannot answer.

    ``yfinance`` raises its own errors, its HTTP layer raises ``OSError`` subclasses, and a
    reply missing a field shows as a lookup, attribute, type or value error.
    """
    from yfinance.exceptions import YFException  # type: ignore[import-untyped]

    return (YFException, OSError, LookupError, AttributeError, TypeError, ValueError)
