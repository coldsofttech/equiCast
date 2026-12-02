"""Account preferences kept in the local SQLite database. It never prints or exits."""

from __future__ import annotations

from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from pathlib import Path

    from equicast.models import User
    from equicast.models.settings import GeneralSettings, MarketSettings


class SettingsStore:
    """Change the preferences of an account."""

    def __init__(self, path: Path | None = None) -> None:
        from equicast.db import Database, SettingsRepository

        self._settings = SettingsRepository(Database(path))

    def update(self, user_id: int, general: GeneralSettings, market: MarketSettings) -> User:
        """Change the preferences of an account.

        Raises:
            ValidationError: If a value is not one of the supported choices.
            UnknownUserError: If no account has this id.
        """
        from equicast.config.choices import validate_general, validate_market
        from equicast.errors import UnknownUserError
        from equicast.users import user_from_row

        validate_general(general)
        validate_market(market)
        row = self._settings.update(user_id, general, market)
        if row is None:
            raise UnknownUserError("user not found")
        return user_from_row(row)
