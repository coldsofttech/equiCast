"""The community's ISIN list, fetched from GitHub Pages and kept on disk."""

import re
from pathlib import Path
from typing import Any

from equicast.community.community import CommunityList, config_path
from equicast.config import catalog

_SETTINGS = catalog.section("isin", catalog.ISIN)
COMMUNITY_URL: str = _SETTINGS["community_url"]
CONFIG_DIR: str = _SETTINGS["config_dir"]
CACHE_FILE: str = _SETTINGS["cache_file"]
SEED_FILE = Path(__file__).parent / "data" / "isin_overrides.json"
MAX_LIST_BYTES: int = _SETTINGS["max_list_bytes"]
FETCH_TIMEOUT: int = _SETTINGS["fetch_timeout"]

ISIN_PATTERN = re.compile(r"[A-Z]{2}[A-Z0-9]{9}[0-9]")


def community_cache_path() -> Path:
    """Return ``<local app data>/ColdSoft Technologies/equiCast/Config/isin_overrides.json``."""
    return config_path(CONFIG_DIR, CACHE_FILE)


def _key(ticker: str, exchange: str) -> str:
    return f"{ticker.upper()}|{exchange.upper()}"


def _overrides_of(overrides: Any) -> dict[str, str]:
    if not isinstance(overrides, dict):
        return {}
    return {
        key.upper(): isin.upper()
        for key, isin in overrides.items()
        if isinstance(key, str) and isinstance(isin, str) and ISIN_PATTERN.fullmatch(isin.upper())
    }


class CommunityIsinList(CommunityList[dict[str, str]]):
    """The ISINs the community has filled in, fetched from GitHub Pages and kept on disk."""

    KEY = "overrides"

    def __init__(
        self,
        cache_path: Path | None = None,
        url: str = COMMUNITY_URL,
        seed_path: Path = SEED_FILE,
    ) -> None:
        super().__init__(
            cache_path or community_cache_path(), url, seed_path, MAX_LIST_BYTES, FETCH_TIMEOUT
        )

    def parse(self, raw: Any) -> dict[str, str]:
        return _overrides_of(raw)

    def lookup(self, ticker: str, exchange: str = "") -> str | None:
        """Return the community's ISIN for a ticker on an exchange, or ``None``.

        A ticker listed without an exchange matches any exchange.
        """
        overrides = self.items()
        return overrides.get(_key(ticker, exchange)) or overrides.get(_key(ticker, ""))
