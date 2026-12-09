"""The signed-in user a session acts for."""

from __future__ import annotations


class _Scope:
    """Hold the id of the signed-in user and refuse to hand it out after logout."""

    def __init__(self, user_id: int) -> None:
        self._user_id: int | None = user_id

    @property
    def id(self) -> int:
        """Return the user id.

        Raises:
            NotLoggedInError: If the session was logged out.
        """
        if self._user_id is None:
            from equicast.errors import NotLoggedInError

            raise NotLoggedInError("the session was logged out")
        return self._user_id

    def end(self) -> None:
        """Forget the user."""
        self._user_id = None
