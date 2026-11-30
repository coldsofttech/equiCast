"""The tickers the community has added, passed to the market package's list of securities."""

from pathlib import Path
from typing import Any

from equicast.community.community import CommunityList, config_path
from equicast.config import catalog

_SETTINGS = catalog.section("tickers", catalog.TICKERS)
COMMUNITY_URL: str = _SETTINGS["community_url"]
CONFIG_DIR: str = _SETTINGS["config_dir"]
CACHE_FILE: str = _SETTINGS["cache_file"]
SEED_FILE = Path(__file__).parent / "data" / "tickers.json"
MAX_LIST_BYTES: int = _SETTINGS["max_list_bytes"]
FETCH_TIMEOUT: int = _SETTINGS["fetch_timeout"]
ISSUES_URL: str = _SETTINGS["issues_url"]
ISSUE_LABEL: str = _SETTINGS["issue_label"]
REPORT_TEMPLATE: str = _SETTINGS["report_template"]
MAX_REQUEST_SYMBOL = 50


def community_cache_path() -> Path:
    """Return ``<local app data>/ColdSoft Technologies/equiCast/Config/tickers.json``."""
    return config_path(CONFIG_DIR, CACHE_FILE)


def request_url(query: str, instrument_type: str = "") -> str:
    """Return the GitHub address of a prefilled issue asking for a missing ticker.

    The title is ``[Ticker] <SYMBOL>: missing ticker`` and the issue carries the
    ``ticker-missing`` label, so requests can be told apart from other issues.

    Raises:
        ValidationError: If the text is empty or too long to be a symbol.
    """
    from urllib.parse import urlencode

    from equicast.errors import ValidationError

    symbol = " ".join(query.split()).upper()
    if not symbol or len(symbol) > MAX_REQUEST_SYMBOL:
        raise ValidationError(f"symbol must be between 1 and {MAX_REQUEST_SYMBOL} characters")
    kind = " ".join(instrument_type.replace("|", "/").split()) or "-"
    body = (
        catalog.read_template(REPORT_TEMPLATE)
        .rstrip()
        .format(symbol=symbol.replace("|", "/"), instrument_type=kind)
    )
    query_string = urlencode(
        {"title": f"[Ticker] {symbol}: missing ticker", "labels": ISSUE_LABEL, "body": body}
    )
    return f"{ISSUES_URL}?{query_string}"


class CommunityTickers(CommunityList[list[dict[str, str]]]):
    """``{"symbol", "name", "type", ...}`` entries; each needs a symbol, a name and a known type."""

    KEY = "listings"

    def __init__(
        self,
        cache_path: Path | None = None,
        url: str = COMMUNITY_URL,
        seed_path: Path = SEED_FILE,
    ) -> None:
        super().__init__(
            cache_path or community_cache_path(),
            url,
            seed_path,
            MAX_LIST_BYTES,
            FETCH_TIMEOUT,
        )

    def parse(self, raw: Any) -> list[dict[str, str]]:
        from equicast_screener.listings.catalog import valid_listing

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
        from equicast_screener.listings import catalog as listings

        listings.set_extra(
            item
            for entry in self.items()
            if (item := listings.valid_listing(entry)) is not None
        )

    def refresh_and_apply(self) -> bool:
        """Fetch the list again and apply it; return whether a newer one was stored."""
        updated = self.refresh()
        if updated:
            self.apply()
        return updated
