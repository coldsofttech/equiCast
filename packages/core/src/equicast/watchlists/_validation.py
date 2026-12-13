"""Cleans and checks what a watchlist is given."""

from __future__ import annotations

from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from collections.abc import Iterable

_FILE = "watchlists.core.toml"


def _limit(name: str) -> int:
    from equicast._config import _catalog as catalog

    return int(catalog._section("limits", _FILE)[name])


def _default_name() -> str:
    from equicast._config import _catalog as catalog

    return str(catalog._section("defaults", _FILE)["name"])


def _check_length(label: str, value: str, name: str) -> None:
    from equicast.errors import ValidationError

    if len(value) > _limit(name):
        raise ValidationError(f"{label} must be at most {_limit(name)} characters")


def _validate(name: str, description: str, icon: str | None) -> tuple[str, str, str | None]:
    """Return the cleaned details, or raise ``ValidationError`` if any are invalid."""
    from equicast.errors import ValidationError

    name = name.strip()
    description = description.strip()
    icon = (icon or "").strip() or None
    if not name:
        raise ValidationError("name must not be empty")
    _check_length("name", name, "name")
    _check_length("description", description, "description")
    _check_length("icon", icon or "", "icon")
    return name, description, icon


def _validate_note(note: str) -> str:
    note = note.strip()
    _check_length("note", note, "note")
    return note


def _validate_symbols(symbols: Iterable[str]) -> list[str]:
    """Return the symbols upper-cased and without repeats, in the order given."""
    from equicast.errors import ValidationError

    cleaned: dict[str, None] = {}
    for raw in symbols:
        symbol = raw.strip().upper()
        if not symbol:
            raise ValidationError("symbol must not be empty")
        _check_length("symbol", symbol, "symbol")
        cleaned[symbol] = None
    if not cleaned:
        raise ValidationError("give at least one symbol")
    return list(cleaned)
