"""What the product's host and client objects provide."""

from __future__ import annotations

from typing import TYPE_CHECKING, Protocol

if TYPE_CHECKING:
    from datetime import datetime
    from pathlib import Path


class LicensingSource(Protocol):
    """What the host object (given to an add-on) and the client object provide."""

    @property
    def settings_path(self) -> Path:
        """The JSON file that stores settings, including the licence text."""
        ...

    def revoked_license_ids(self) -> frozenset[str]:
        """Return the licence ids the product has revoked."""
        ...

    def features_enabled(self) -> bool:
        """Return ``False`` when the product has turned paid features off."""
        ...

    def trusted_now(self) -> datetime | None:
        """Return a timezone-aware time the user cannot wind back, or ``None`` to use local time."""
        ...
