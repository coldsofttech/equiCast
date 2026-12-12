"""The host object add-ons read the installed license through."""

from __future__ import annotations

from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from datetime import datetime
    from pathlib import Path


class _Host:
    """What ``equicast_addon_api.LicensingSource`` asks of a product."""

    @property
    def settings_path(self) -> Path:
        from equicast._config import _catalog as catalog
        from equicast._db import default_db_path

        name: str = catalog._section("files", "licensing.core.toml")["settings"]
        return default_db_path().parent / name

    def revoked_license_ids(self) -> frozenset[str]:
        return frozenset()

    def features_enabled(self) -> bool:
        return True

    def trusted_now(self) -> datetime:
        # The local clock. The licensing runtime rejects every license if a source gives no time.
        from datetime import UTC, datetime

        return datetime.now(UTC)
