"""The compact form a chart is stored in: the shape of the weekly closes, in 16 bits a point.

Only the shape is shown (the baseline is the first value), so each close is kept as a whole number
between the lowest and the highest close. The two ends of that range are kept as 32-bit floats in
front, so the first and the highest and lowest closes come back as they were.
"""

from __future__ import annotations

import struct
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from collections.abc import Sequence

_WEEKS_PER_YEAR = 52
_RANGE = struct.Struct("<ff")
_STEPS = 0xFFFF


def _encode_chart(values: Sequence[float]) -> bytes:
    """Return the closes, oldest first, as the lowest, the highest and a 16-bit step for each.

    No closes give no bytes at all, which marks a security whose history was looked up and
    found too short to draw.
    """
    if not values:
        return b""
    low, high = min(values), max(values)
    # Round the ends to what is stored, so every step is measured against what is read back.
    low32, high32 = _RANGE.unpack(_RANGE.pack(low, high))
    span = high32 - low32
    steps = [
        0 if span <= 0 else min(_STEPS, max(0, round((value - low32) / span * _STEPS)))
        for value in values
    ]
    return _RANGE.pack(low, high) + struct.pack(f"<{len(steps)}H", *steps)


def _decode_chart(data: bytes | None) -> tuple[float, ...]:
    """Return the closes a chart was stored from, oldest first; none for no or unreadable data."""
    if not data or len(data) < _RANGE.size + 2 or (len(data) - _RANGE.size) % 2:
        return ()
    low, high = _RANGE.unpack_from(data)
    count = (len(data) - _RANGE.size) // 2
    steps = struct.unpack_from(f"<{count}H", data, _RANGE.size)
    span = high - low
    return tuple(float(low + step / _STEPS * span) for step in steps)
