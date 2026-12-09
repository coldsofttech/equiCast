"""The tickers the community has added, passed to the market package's list of securities."""

from __future__ import annotations

from typing import TYPE_CHECKING, Any

from equicast.community._community import CommunityList

if TYPE_CHECKING:
    from pathlib import Path


def _settings() -> Any:
    from equicast._config import _catalog as catalog

    return catalog._section("tickers", catalog._TICKERS)


def _community_cache_path() -> Path:
    """Return ``<local app data>/ColdSoft Technologies/equiCast/Config/tickers.json``."""
    from equicast.community._community import _config_path

    settings = _settings()
    return _config_path(settings["config_dir"], settings["cache_file"])


def ticker_request_url(query: str, instrument_type: str = "") -> str:
    """Return the GitHub address of a prefilled issue asking for a missing ticker.

    The title is ``[Ticker] <SYMBOL>: missing ticker`` and the issue carries the
    ``ticker-missing`` label, so requests can be told apart from other issues.

    Raises:
        ValidationError: If the text is empty or too long to be a symbol.
    """
    from urllib.parse import urlencode

    from equicast._config import _catalog as catalog
    from equicast.errors import ValidationError

    settings = _settings()
    symbol = " ".join(query.split()).upper()
    limit: int = settings["max_request_symbol"]
    if not symbol or len(symbol) > limit:
        raise ValidationError(f"symbol must be between 1 and {limit} characters")
    kind = " ".join(instrument_type.replace("|", "/").split()) or "-"
    body = (
        catalog._read_template(settings["report_template"])
        .rstrip()
        .format(symbol=symbol.replace("|", "/"), instrument_type=kind)
    )
    query_string = urlencode(
        {
            "title": f"[Ticker] {symbol}: missing ticker",
            "labels": settings["issue_label"],
            "body": body,
        }
    )
    return f"{settings['issues_url']}?{query_string}"


class CommunityTickers(CommunityList[list[dict[str, str]]]):
    """``{"symbol", "name", "type", ...}`` entries; each needs a symbol, a name and a known type."""

    KEY = "listings"

    def __init__(
        self,
        cache_path: Path | None = None,
        url: str | None = None,
        seed_path: Path | None = None,
    ) -> None:
        from pathlib import Path

        settings = _settings()
        super().__init__(
            cache_path or _community_cache_path(),
            url or settings["community_url"],
            seed_path or Path(__file__).parent / "data" / "tickers.json",
            settings["max_list_bytes"],
            settings["fetch_timeout"],
        )

    def parse(self, raw: Any) -> list[dict[str, str]]:
        from equicast.screener import valid_listing

        if not isinstance(raw, list):
            return []
        found: list[dict[str, str]] = []
        for item in raw:
            listing = valid_listing(item)
            # A community entry is a request for a ticker, so it must say what the ticker is.
            if listing is not None and listing.name:
                found.append(
                    {
                        "symbol": listing.symbol,
                        "name": listing.name,
                        "type": listing.instrument_type,
                        "exchange": listing.exchange,
                        "region": listing.region,
                        "currency": listing.currency,
                    }
                )
        return found

    def apply(self) -> None:
        """Give the market package the stored tickers, to add to (or correct) its own."""
        from equicast.screener import set_extra_listings, valid_listing

        set_extra_listings(
            item for entry in self.items() if (item := valid_listing(entry)) is not None
        )

    def refresh_and_apply(self) -> bool:
        """Fetch the list again and apply it; return whether a newer one was stored."""
        updated = self.refresh()
        if updated:
            self.apply()
        return updated
