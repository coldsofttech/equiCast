"""Install, remove, read and request the license of the installed add-ons."""

from __future__ import annotations

from typing import TYPE_CHECKING, Any

from equicast._license._models import (
    LicensedFeature,
    LicenseInfo,
    LicenseRequest,
    LicenseType,
)

if TYPE_CHECKING:
    from equicast.errors import NoAddonsError


def _no_addons() -> NoAddonsError:
    from equicast.errors import NoAddonsError

    return NoAddonsError("No add-ons installed.")


def _licensed_addons() -> dict[str, Any]:
    """Return the installed add-ons that take a license."""
    from equicast._addons._loader import _load_addons

    return {name: addon for name, addon in _load_addons().items() if hasattr(addon, "license")}


def _type_of(kind: str | None) -> str | None:
    if kind is None:
        return None
    return "trial" if kind == "trial" else "pro"


def _license_types() -> tuple[LicenseType, ...]:
    from equicast._config import _catalog as catalog

    types = catalog._section("types", "licensing.core.toml")
    return tuple(LicenseType(key, name) for key, name in types.items())


def license_status() -> LicenseInfo:
    """Return the license types, what is installed and what the license unlocks. It never raises."""
    addons = _licensed_addons()
    features = []
    checked = None
    for name, addon in addons.items():
        try:
            unlocked = bool(addon.license.allowed())
            label = str(addon.license.kit.spec.label)
            found = addon.license.check() if addon.license.token() else None
        except Exception:  # noqa: S112 - a broken add-on unlocks nothing
            continue
        features.append(LicensedFeature(name, label, unlocked))
        if found is not None and (checked is None or unlocked):
            checked = found
    active = any(feature.unlocked for feature in features)
    if checked is None:
        return LicenseInfo(bool(addons), active, features=tuple(features), types=_license_types())
    return LicenseInfo(
        addons_installed=True,
        active=active,
        type=_type_of(checked.kind),
        status=str(checked.status.value),
        detail=str(checked.detail),
        expires=checked.valid_until,
        features=tuple(features),
        types=_license_types(),
    )


def set_license(token: str) -> LicenseInfo:
    """Install ``token`` and return what it unlocks, detecting whether it is Trial or Pro.

    Raises ``NoAddonsError`` without add-ons, and ``LicenseError`` (installing nothing) if the
    license unlocks none of them on this device.
    """
    addons = _licensed_addons()
    if not addons:
        raise _no_addons()
    reason = ""
    installed = False
    for addon in addons.values():
        try:
            addon.license.install(token)
            installed = True
        except Exception as error:
            reason = reason or str(error)
    if not installed:
        from equicast.errors import LicenseError

        raise LicenseError(reason or "That license could not be installed.")
    return license_status()


def remove_license() -> LicenseInfo:
    """Remove the installed license. Raises ``NoAddonsError`` without add-ons."""
    addons = _licensed_addons()
    if not addons:
        raise _no_addons()
    for addon in addons.values():
        addon.license.remove()
    return license_status()


def request_license(license_type: str) -> LicenseRequest:
    """Return this device's hash and how to ask for a ``"trial"`` or ``"pro"`` license."""
    from equicast._config import _catalog as catalog

    types = catalog._section("types", "licensing.core.toml")
    if license_type not in types:
        from equicast.errors import ValidationError

        raise ValidationError(f"The license type must be one of: {', '.join(types)}.")
    from equicast._license._device import _device_hash

    device_hash = _device_hash()
    email = str(catalog._section("contact", "licensing.core.toml")["email"])
    name = types[license_type]
    subject = f"equiCast {name} license request"
    message = f"Please issue an equiCast {name} license for my device.\n\nDevice ID: {device_hash}"
    return LicenseRequest(license_type, device_hash, email, subject, message)
