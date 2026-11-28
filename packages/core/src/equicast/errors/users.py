"""Errors about user accounts."""


class InvalidCredentialsError(Exception):
    """Raised when the username or password is wrong."""


class UserExistsError(Exception):
    """Raised when the username is already taken."""
