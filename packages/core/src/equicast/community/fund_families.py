"""The fund issuers the community has added, passed to the market package for website lookups."""

from pathlib import Path
from typing import Any

from equicast.community.community import CommunityList, config_path
from equicast.config import catalog

_SETTINGS = catalog.section("fund_families", catalog.FUND_FAMILIES)
COMMUNITY_URL: str = _SETTINGS["community_url"]
CONFIG_DIR: str = _SETTINGS["config_dir"]
CACHE_FILE: str = _SETTINGS["cache_file"]
SEED_FILE = Path(__file__).parent / "data" / "fund_families.json"
MAX_LIST_BYTES: int = _SETTINGS["max_list_bytes"]
FETCH_TIMEOUT: int = _SETTINGS["fetch_timeout"]


def community_cache_path() -> Path:
    """Return ``<local app data>/ColdSoft Technologies/equiCast/Config/fund_families.json``."""
    return config_path(CONFIG_DIR, CACHE_FILE)


class CommunityFundFamilies(CommunityList[list[dict[str, str]]]):
    """``{"keyword": ..., "website": ...}`` entries; a website must be an ``https://`` address."""

    KEY = "families"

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
        if not isinstance(raw, list):
            return []
        return [
            {"keyword": item["keyword"].strip().lower(), "website": item["website"].strip()}
            for item in raw
            if isinstance(item, dict)
            and isinstance(item.get("keyword"), str)
            and isinstance(item.get("website"), str)
            and item["keyword"].strip()
            and item["website"].strip().startswith("https://")
        ]

    def apply(self) -> None:
        """Give the market package the stored entries, to try before its own."""
        from equicast_market import fund_families

        fund_families.set_extra((item["keyword"], item["website"]) for item in self.items())

    def refresh_and_apply(self) -> bool:
        """Fetch the list again and apply it; return whether a newer one was stored."""
        updated = self.refresh()
        if updated:
            self.apply()
        return updated
