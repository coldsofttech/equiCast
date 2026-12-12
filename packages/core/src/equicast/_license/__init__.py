"""Licensing of the Pro add-ons. This package holds no keys and verifies nothing itself."""

from __future__ import annotations

from equicast._license._manage import (
    license_status,
    remove_license,
    request_license,
    set_license,
)
from equicast._license._models import (
    LicensedFeature,
    LicenseInfo,
    LicenseRequest,
    LicenseType,
)

__all__ = [
    "LicenseInfo",
    "LicenseRequest",
    "LicenseType",
    "LicensedFeature",
    "license_status",
    "remove_license",
    "request_license",
    "set_license",
]
