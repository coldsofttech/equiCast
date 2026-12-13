from __future__ import annotations


def _validate(
    name: str, account_type: str, description: str, vendor: str, icon: str | None
) -> tuple[str, str, str, str | None]:
    """Return the cleaned details, or raise ``ValidationError`` if any are invalid."""
    from equicast._config import _catalog as catalog
    from equicast._config._choices import ACCOUNT_TYPE_CODES
    from equicast.errors import ValidationError

    max_length = catalog._section("account_limits", catalog._ACCOUNTS)
    name = name.strip()
    description = description.strip()
    vendor = vendor.strip()
    icon = (icon or "").strip() or None
    if not name:
        raise ValidationError("name must not be empty")
    if account_type not in ACCOUNT_TYPE_CODES:
        raise ValidationError(f"account type must be one of: {', '.join(ACCOUNT_TYPE_CODES)}")
    limits = (
        ("name", name, max_length["name"]),
        ("description", description, max_length["description"]),
        ("vendor", vendor, max_length["vendor"]),
        ("icon", icon or "", max_length["icon"]),
    )
    for label, value, limit in limits:
        if len(value) > limit:
            raise ValidationError(f"{label} must be at most {limit} characters")
    return name, description, vendor, icon
