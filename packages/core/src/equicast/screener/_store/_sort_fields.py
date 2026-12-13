"""The fields a screen can be sorted by."""

from __future__ import annotations

from equicast.screener._store._statements import SORTS

SORT_FIELDS: tuple[str, ...] = tuple(SORTS)
