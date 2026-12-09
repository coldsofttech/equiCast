from __future__ import annotations

from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from collections.abc import Iterable


def _validate(name: str, description: str, icon: str | None) -> tuple[str, str, str | None]:
    """Return the cleaned details, or raise ``ValidationError`` if any are invalid."""
    from equicast._config import _catalog as catalog
    from equicast.errors import ValidationError

    max_length = catalog._section("pie_limits", catalog._PIES)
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


def _validate_allocations(allocations: Iterable[tuple[str, float]]) -> list[tuple[str, float]]:
    """Return the cleaned allocations, or raise ``ValidationError`` if they are not a valid pie.

    An empty set is a valid pie; any other set must total exactly 100%.
    """
    from math import isfinite

    from equicast.errors import ValidationError

    cleaned: list[tuple[str, float]] = []
    seen: set[str] = set()
    hundredths = 0
    for raw_symbol, pct in allocations:
        symbol = raw_symbol.strip().upper()
        if not symbol:
            raise ValidationError("symbol must not be empty")
        if symbol in seen:
            raise ValidationError(f"{symbol} is in the pie more than once")
        seen.add(symbol)
        if not isfinite(pct) or pct <= 0 or pct > 100:
            raise ValidationError(f"{symbol}: allocation must be above 0 and at most 100")
        units = round(pct * 100)
        if abs(pct * 100 - units) > 1e-6:
            raise ValidationError(f"{symbol}: allocation must have at most 2 decimals")
        hundredths += units
        cleaned.append((symbol, units / 100))
    if cleaned and hundredths != 10_000:
        raise ValidationError(f"allocations must total exactly 100%, not {hundredths / 100:g}%")
    return cleaned
