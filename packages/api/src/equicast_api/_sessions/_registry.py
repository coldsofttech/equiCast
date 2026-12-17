"""The signed-in sessions, kept in memory and looked up by an opaque bearer token."""

from __future__ import annotations

import hashlib
import secrets
import time
from dataclasses import dataclass
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from collections.abc import Callable

    from equicast import Session


def _key(token: str) -> str:
    """Return the registry key of a token; the raw token is never stored."""
    return hashlib.sha256(token.encode()).hexdigest()


@dataclass
class _Entry:
    session: Session
    last_seen: float


class SessionRegistry:
    """Hold one core ``Session`` per signed-in token, and end it when idle or revoked."""

    def __init__(self, idle_seconds: float, clock: Callable[[], float] = time.monotonic) -> None:
        import threading

        self._idle = idle_seconds
        self._clock = clock
        self._entries: dict[str, _Entry] = {}
        self._lock = threading.Lock()

    def open(self, session: Session) -> str:
        """Keep the session and return the token that reaches it."""
        token = secrets.token_urlsafe(32)
        with self._lock:
            self._sweep()
            self._entries[_key(token)] = _Entry(session, self._clock())
        return token

    def get(self, token: str) -> Session | None:
        """Return the session for the token and refresh its idle timer, or ``None``."""
        with self._lock:
            entry = self._entries.get(_key(token))
            if entry is None:
                return None
            now = self._clock()
            if now - entry.last_seen > self._idle:
                self._end(_key(token))
                return None
            entry.last_seen = now
            return entry.session

    def close(self, token: str) -> None:
        """Log the session out and forget it."""
        with self._lock:
            self._end(_key(token))

    def drop_user(self, user_id: int, keep: str | None = None) -> None:
        """Forget every session of the user, except the one reached by ``keep``."""
        spared = _key(keep) if keep is not None else None
        with self._lock:
            for key, entry in list(self._entries.items()):
                if entry.session.user.id == user_id and key != spared:
                    self._end(key)

    def drop_username(self, username: str) -> None:
        """Forget every session whose user has this username."""
        with self._lock:
            for key, entry in list(self._entries.items()):
                if entry.session.user.username == username:
                    self._end(key)

    def _sweep(self) -> None:
        now = self._clock()
        for key, entry in list(self._entries.items()):
            if now - entry.last_seen > self._idle:
                self._end(key)

    def _end(self, key: str) -> None:
        entry = self._entries.pop(key, None)
        if entry is not None:
            entry.session.logout()
