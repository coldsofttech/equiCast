"""What licensing reports."""

from __future__ import annotations

from dataclasses import dataclass
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from datetime import datetime


@dataclass(frozen=True)
class LicensedFeature:
    """One installed add-on and whether the license unlocks it."""

    id: str
    name: str
    unlocked: bool


@dataclass(frozen=True)
class LicenseType:
    """A kind of license that can be requested."""

    id: str
    name: str


@dataclass(frozen=True)
class LicenseInfo:
    """The installed add-ons and license."""

    addons_installed: bool
    active: bool
    """Whether the license unlocks at least one installed add-on."""
    type: str | None = None
    """``"trial"`` or ``"pro"``, or ``None`` without a readable license."""
    status: str | None = None
    """The state of the installed license, such as ``"ok"`` or ``"expired"``."""
    detail: str = ""
    expires: datetime | None = None
    features: tuple[LicensedFeature, ...] = ()
    types: tuple[LicenseType, ...] = ()


@dataclass(frozen=True)
class LicenseRequest:
    """What a user sends to ask for a license bound to this device."""

    type: str
    device_hash: str
    email: str
    subject: str
    message: str
