"""The four questions licensing asks, answered from the product's host or client object."""

from __future__ import annotations

from typing import TYPE_CHECKING

from equicast_addon_api._settings._store import JsonSettings, _NoSettings

if TYPE_CHECKING:
    from datetime import datetime

    from equicast_addon_api._source import LicensingSource


class Licensing:
    """Answer licensing's questions from a :class:`LicensingSource`.

    Without a source (``None``) there is no licence, which is Free. Errors raised by the source
    pass through unchanged.
    """

    def __init__(self, source: LicensingSource | None) -> None:
        self._source = source

    def settings(self) -> JsonSettings:
        """Return the store that holds the licence text."""
        if self._source is None:
            return _NoSettings()
        return JsonSettings(self._source.settings_path)

    def revoked_license_ids(self) -> frozenset[str]:
        """Return the licence ids the product has revoked."""
        if self._source is None:
            return frozenset()
        return frozenset(self._source.revoked_license_ids())

    def enabled(self) -> bool:
        """Return ``False`` when paid features are turned off. Free features are not affected."""
        return self._source is None or bool(self._source.features_enabled())

    def trusted_now(self) -> datetime | None:
        """Return the product's trusted time, or ``None`` to use the local clock."""
        return None if self._source is None else self._source.trusted_now()
