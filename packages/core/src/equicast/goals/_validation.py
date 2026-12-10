"""Cleans and checks what a goal is given."""

from __future__ import annotations

from typing import TYPE_CHECKING, Any

if TYPE_CHECKING:
    from collections.abc import Iterable

    from equicast.models import GoalSource

_FILE = "goals.core.toml"


def _section(name: str) -> Any:
    from equicast._config import _catalog as catalog

    return catalog._section(name, _FILE)


def _check_length(label: str, value: str, name: str) -> None:
    from equicast.errors import ValidationError

    limit = int(_section("limits")[name])
    if len(value) > limit:
        raise ValidationError(f"{label} must be at most {limit} characters")


def _is_positive(number: float) -> bool:
    from math import isfinite

    return isfinite(number) and number > 0


def _validate(
    name: str,
    purpose: str,
    target_amount: float,
    target_date: str | None,
    custom_purpose: str,
    description: str,
    icon: str | None,
) -> dict[str, Any]:
    """Return the cleaned details, or raise ``ValidationError`` if any are invalid."""
    from datetime import date

    from equicast.errors import ValidationError

    name = name.strip()
    description = description.strip()
    custom_purpose = custom_purpose.strip() if purpose == "other" else ""
    target_date = (target_date or "").strip() or None
    icon = (icon or "").strip() or None
    if not name:
        raise ValidationError("name must not be empty")
    _check_length("name", name, "name")
    _check_length("description", description, "description")
    _check_length("icon", icon or "", "icon")
    if purpose not in _section("choices")["purposes"]:
        raise ValidationError("choose one of the goal purposes")
    if purpose == "other" and not custom_purpose:
        raise ValidationError("say what the goal is for")
    _check_length("purpose", custom_purpose, "custom_purpose")
    if not _is_positive(target_amount):
        raise ValidationError("target must be above zero")
    if target_date is not None:
        try:
            target_date = date.fromisoformat(target_date).isoformat()
        except ValueError:
            raise ValidationError("target date must be a date such as 2030-01-31") from None
    return {
        "name": name,
        "purpose": purpose,
        "custom_purpose": custom_purpose,
        "description": description,
        "icon": icon,
        "target_amount": float(target_amount),
        "target_date": target_date,
    }


def _validate_sources(
    sources: Iterable[GoalSource], accounts: set[int], pies: dict[int, int]
) -> list[GoalSource]:
    """Check the sources against the user's accounts and pies (pie id to account id).

    Raises:
        ValidationError: If a share is invalid, a source is repeated, or a pie is given together
            with its own account, which would count its money twice.
        UnknownAccountError: If the user has no account with a given id.
        UnknownPieError: If the user has no pie with a given id.
    """
    from equicast.errors import UnknownAccountError, UnknownPieError, ValidationError

    items = list(sources)
    seen: set[tuple[int | None, int | None]] = set()
    for source in items:
        if (source.account_id is None) == (source.pie_id is None):
            raise ValidationError("each source is either an account or a pie")
        if source.account_id is not None and source.account_id not in accounts:
            raise UnknownAccountError("account not found")
        if source.pie_id is not None and source.pie_id not in pies:
            raise UnknownPieError("pie not found")
        if source.share_type not in _section("choices")["share_types"]:
            raise ValidationError("a share is a percent or an amount")
        if not _is_positive(source.share_value):
            raise ValidationError("a share must be above zero")
        if source.share_type == "percent" and source.share_value > 100:
            raise ValidationError("a percentage share must be at most 100")
        key = (source.account_id, source.pie_id)
        if key in seen:
            raise ValidationError("list each account or pie only once")
        seen.add(key)
    whole = {source.account_id for source in items if source.account_id is not None}
    if any(pies[source.pie_id] in whole for source in items if source.pie_id is not None):
        raise ValidationError("a pie is already counted in its account; choose one of the two")
    return items
