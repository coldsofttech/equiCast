"""Searching market data for instruments, whichever vendor supplies it."""

from equicast_market import Instrument, MarketDataProvider

from equicast.errors import ValidationError

MAX_QUERY_LENGTH = 50
MAX_RESULTS = 25
MAX_WEBSITE_LENGTH = 253


class MarketSearch:
    """Find instruments by ticker or name through a market data provider."""

    def __init__(self, provider: MarketDataProvider) -> None:
        self._provider = provider

    def search(self, query: str, limit: int = 10) -> list[Instrument]:
        """Return the instruments matching a ticker or name, best match first.

        Raises:
            ValidationError: If the query is empty or too long, or the limit is out of range.
            equicast_market.MarketDataError: If the vendor cannot be reached.
        """
        query = query.strip()
        if not query:
            raise ValidationError("query must not be empty")
        if len(query) > MAX_QUERY_LENGTH:
            raise ValidationError(f"query must be at most {MAX_QUERY_LENGTH} characters")
        if not 1 <= limit <= MAX_RESULTS:
            raise ValidationError(f"limit must be between 1 and {MAX_RESULTS}")
        return self._provider.search(query, limit)

    def icon(self, website: str) -> bytes | None:
        """Return the icon image for a company website, or ``None`` if there is none.

        Raises:
            ValidationError: If the website is empty or too long.
            equicast_market.MarketDataError: If the vendor cannot be reached.
        """
        website = website.strip()
        if not website or len(website) > MAX_WEBSITE_LENGTH:
            raise ValidationError(f"website must be between 1 and {MAX_WEBSITE_LENGTH} characters")
        return self._provider.icon(website)
