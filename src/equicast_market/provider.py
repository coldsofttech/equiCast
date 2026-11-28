"""The interface every market data vendor implements."""

from typing import Protocol

from equicast_market.models import Instrument


class MarketDataProvider(Protocol):
    """A source of market data."""

    def search(self, query: str, limit: int = 10) -> list[Instrument]:
        """Return the instruments matching a ticker or name, best match first.

        Raises:
            MarketDataError: If the vendor cannot be reached or returns unusable data.
        """
        ...

    def icon(self, website: str) -> bytes | None:
        """Return the icon image for a company website, or ``None`` if there is none.

        Raises:
            MarketDataError: If the vendor cannot be reached.
        """
        ...
