from __future__ import annotations


def validate(name: str, description: str, icon: str | None) -> tuple[str, str, str | None]:
    """Return the cleaned details, or raise ``ValidationError`` if any are invalid."""
    from equicast.config import catalog
    from equicast.errors import ValidationError

    max_length = catalog.section("pie_limits", catalog.PIES)
    name = name.strip()
    description = description.strip()
    icon = (icon or "").strip() or None
    if not name:
        raise ValidationError("name must not be empty")
    limits = (
        ("name", name, max_length["name"]),
        ("description", description, max_length["description"]),
        ("icon", icon or "", max_length["icon"]),
    )
    for label, value, limit in limits:
        if len(value) > limit:
            raise ValidationError(f"{label} must be at most {limit} characters")
    return name, description, icon
