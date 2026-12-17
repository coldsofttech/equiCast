"""Helpers the readers share."""

from __future__ import annotations

from typing import TYPE_CHECKING

if TYPE_CHECKING:
    import csv
    from typing import IO, Any


def read(file: IO[Any]) -> csv.DictReader[str]:
    """Open a file or bytes as a CSV reader; a BOM is dropped."""
    import csv
    import io

    from equicast.integrations._errors import ImportParseError

    content = file.read()
    if isinstance(content, bytes):
        try:
            content = content.decode("utf-8-sig")
        except UnicodeDecodeError:
            raise ImportParseError("the file is not UTF-8 text") from None
    return csv.DictReader(io.StringIO(content))


def normalise_header(reader: csv.DictReader[str]) -> set[str]:
    """Match column names case-insensitively, ignoring spaces around them; return them."""
    if reader.fieldnames is not None:
        reader.fieldnames = [name.strip().lower() for name in reader.fieldnames]
    return set(reader.fieldnames or [])


def require(present: set[str], required: tuple[str, ...]) -> None:
    """Raise when any required column is missing, naming each one."""
    from equicast.integrations._errors import ImportParseError

    missing = [column for column in required if column not in present]
    if missing:
        raise ImportParseError(f"missing required column(s): {', '.join(missing)}")


def clean(value: str | None) -> str | None:
    """Return the text without surrounding spaces, or ``None`` when nothing is left."""
    value = (value or "").strip()
    return value or None


def currency(value: str | None) -> str | None:
    """Return a currency code as the market provider spells it, or ``None``."""
    from equicast.integrations._config import _load

    text = clean(value)
    return _load()["currency_aliases"].get(text, text) if text else None


def positive(value: str | None, field: str) -> float:
    """Read a number above 0, or raise a ``ValueError`` that names the field."""
    from equicast.integrations._number import _to_decimal

    text = clean(value)
    if text is None:
        raise ValueError(f"{field} is missing")
    try:
        number = _to_decimal(text)
    except ValueError:
        raise ValueError(f"{field} {text!r} is not a number") from None
    if not number.is_finite() or number <= 0:
        raise ValueError(f"{field} must be above 0, got {text!r}")
    return float(number)


def optional_number(value: str | None, field: str) -> float | None:
    """Read a number of 0 or more, ``None`` when blank, or raise a ``ValueError``."""
    from equicast.integrations._number import _to_decimal

    text = clean(value)
    if text is None:
        return None
    try:
        number = _to_decimal(text)
    except ValueError:
        raise ValueError(f"{field} {text!r} is not a number") from None
    if not number.is_finite() or number < 0:
        raise ValueError(f"{field} must be 0 or more, got {text!r}")
    return float(number)


def is_blank(row: dict[str, str | None]) -> bool:
    """Return whether every cell of a row is empty."""
    return not any(clean(value) for value in row.values() if isinstance(value, str))
