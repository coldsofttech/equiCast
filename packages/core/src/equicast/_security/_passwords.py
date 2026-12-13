"""Salted scrypt password hashing, using only the standard library."""

from __future__ import annotations

from equicast._config import _catalog as catalog

MIN_PASSWORD_LENGTH: int = catalog._section("password", catalog._USERS)["min_length"]
_SALT_BYTES = 16
_SCRYPT = {"n": 2**14, "r": 8, "p": 1}


def new_salt() -> bytes:
    """Return a random salt."""
    import os

    return os.urandom(_SALT_BYTES)


def hash_password(password: str, salt: bytes) -> bytes:
    """Return the scrypt hash of ``password``."""
    import hashlib

    return hashlib.scrypt(password.encode(), salt=salt, **_SCRYPT)


def verify_password(password: str, salt: bytes, expected: bytes) -> bool:
    """Return whether ``password`` hashes to ``expected``, in constant time."""
    import hmac

    return hmac.compare_digest(hash_password(password, salt), expected)


def check_password(password: str) -> None:
    """Raise ``ValidationError`` if ``password`` is too short."""
    from equicast.errors import ValidationError

    if len(password) < MIN_PASSWORD_LENGTH:
        raise ValidationError(f"password must be at least {MIN_PASSWORD_LENGTH} characters")
