"""The community's ISIN list, fetched from GitHub Pages and kept on disk."""

from __future__ import annotations

from functools import cache
from typing import TYPE_CHECKING, Any

from equicast.community._community import CommunityList

if TYPE_CHECKING:
    import re
    from pathlib import Path


def _settings() -> Any:
    from equicast._config import _catalog as catalog

    return catalog._section("isin", catalog._ISIN)


@cache
def _isin_pattern() -> re.Pattern[str]:
    """Return the pattern of a well-formed ISIN, compiled on first use."""
    import re

    return re.compile(r"[A-Z]{2}[A-Z0-9]{9}[0-9]")


def _community_cache_path() -> Path:
    """Return ``<local app data>/ColdSoft Technologies/equiCast/Config/isin_overrides.json``."""
    from equicast.community._community import _config_path

    settings = _settings()
    return _config_path(settings["config_dir"], settings["cache_file"])


def _key(ticker: str, exchange: str) -> str:
    return f"{ticker.upper()}|{exchange.upper()}"


def _overrides_of(overrides: Any) -> dict[str, str]:
    if not isinstance(overrides, dict):
        return {}
    pattern = _isin_pattern()
    return {
        key.upper(): isin.upper()
        for key, isin in overrides.items()
        if isinstance(key, str) and isinstance(isin, str) and pattern.fullmatch(isin.upper())
    }


class CommunityIsinList(CommunityList[dict[str, str]]):
    """The ISINs the community has filled in, fetched from GitHub Pages and kept on disk."""

    KEY = "overrides"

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
            seed_path or Path(__file__).parent / "data" / "isin_overrides.json",
            settings["max_list_bytes"],
            settings["fetch_timeout"],
        )

    def parse(self, raw: Any) -> dict[str, str]:
        return _overrides_of(raw)

    def lookup(self, ticker: str, exchange: str = "") -> str | None:
        """Return the community's ISIN for a ticker on an exchange, or ``None``.

        A ticker listed without an exchange matches any exchange.
        """
        overrides = self.items()
        return overrides.get(_key(ticker, exchange)) or overrides.get(_key(ticker, ""))
