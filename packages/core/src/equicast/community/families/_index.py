"""The index providers the community has added, passed to the market package for website lookups."""

from __future__ import annotations

from typing import TYPE_CHECKING, Any

from equicast.community._community import CommunityList

if TYPE_CHECKING:
    from pathlib import Path


def _settings() -> Any:
    from equicast._config import _catalog as catalog

    return catalog._section("index_providers", catalog._INDEX_PROVIDERS)


def _community_cache_path() -> Path:
    """Return ``<local app data>/ColdSoft Technologies/equiCast/Config/index_providers.json``."""
    from equicast.community._community import _config_path

    settings = _settings()
    return _config_path(settings["config_dir"], settings["cache_file"])


class CommunityIndexProviders(CommunityList[list[dict[str, str]]]):
    """``{"keyword": ..., "website": ...}`` entries; a website must be an ``https://`` address."""

    KEY = "providers"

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
            seed_path or Path(__file__).parent / "data" / "index.json",
            settings["max_list_bytes"],
            settings["fetch_timeout"],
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
        from equicast.market._families import index

        index.set_extra((item["keyword"], item["website"]) for item in self.items())

    def refresh_and_apply(self) -> bool:
        """Fetch the list again and apply it; return whether a newer one was stored."""
        updated = self.refresh()
        if updated:
            self.apply()
        return updated
