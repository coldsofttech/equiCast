"""Reads numbers as written in broker exports, whichever way they group and separate digits."""

from __future__ import annotations

from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from decimal import Decimal

# Characters some exports put between groups of digits: space, no-break spaces, apostrophes.
_GROUPING = " \u00a0\u202f'\u2019"


def _to_decimal(text: str) -> Decimal:
    """Read ``1,234.56``, ``1.234,56``, ``1 234,56``, ``12,5``, ``-3`` or ``(12.50)`` exactly.

    A number in brackets is negative. A lone comma followed by exactly three digits (``1,234``)
    could be a thousands mark or a decimal comma, so it is refused rather than guessed.

    ``inf`` and ``nan`` are returned as such, for the caller to refuse.

    Raises:
        ValueError: If the text is not a number, or is ambiguous.
    """
    import re
    from decimal import Decimal, InvalidOperation

    original = text
    text = text.strip()
    negative = text.startswith("(") and text.endswith(")")
    if negative:
        text = text[1:-1].strip()
    if text.startswith(("+", "-")):
        negative = negative or text[0] == "-"
        text = text[1:]
    if text.lstrip("+-").lower() in ("inf", "infinity", "nan"):
        return Decimal(text)
    text = text.translate({ord(mark): None for mark in _GROUPING})
    if re.fullmatch(r"[0-9]*\.?[0-9]+[eE][+-]?[0-9]+", text):
        number = Decimal(text)  # scientific notation, as spreadsheets write tiny amounts
        return -number if negative else number
    if not re.fullmatch(r"[0-9.,]+", text):
        raise ValueError(f"{original!r} is not a number")
    if "," in text and "." in text:
        decimal_mark = "," if text.rfind(",") > text.rfind(".") else "."
        thousands = "." if decimal_mark == "," else ","
        whole, _, fraction = text.rpartition(decimal_mark)
        text = _grouped(whole, thousands, original) + "." + fraction
    elif text.count(",") > 1 or text.count(".") > 1:
        mark = "," if "," in text else "."
        text = _grouped(text, mark, original)
    elif "," in text:
        whole, _, fraction = text.partition(",")
        if len(fraction) == 3 and whole != "0":
            raise ValueError(f"{original!r} is ambiguous: a thousands mark or a decimal comma")
        text = f"{whole}.{fraction}"
    try:
        number = Decimal(text)
    except InvalidOperation:
        raise ValueError(f"{original!r} is not a number") from None
    return -number if negative else number


def _grouped(text: str, mark: str, original: str) -> str:
    """Remove ``mark`` used as a thousands separator, which must group the digits by three."""
    groups = text.split(mark)
    if not groups[0] or len(groups[0]) > 3 or any(len(group) != 3 for group in groups[1:]):
        raise ValueError(f"{original!r} is not a number")
    return "".join(groups)
