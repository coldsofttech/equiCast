"""Account preferences kept in the local SQLite database. It never prints or exits."""

from pathlib import Path

from equicast.db import Database, SettingsRepository
from equicast.errors import UnknownUserError
from equicast.models import User
from equicast.models.settings import GeneralSettings, MarketSettings
from equicast.settings.general import validate_general
from equicast.settings.market import validate_market
from equicast.users import user_from_row


class SettingsStore:
    """Change the preferences of an account."""

    def __init__(self, path: Path | None = None) -> None:
        self._settings = SettingsRepository(Database(path))

    def update(self, user_id: int, general: GeneralSettings, market: MarketSettings) -> User:
        """Change the preferences of an account.

        Raises:
            ValidationError: If a value is not one of the supported choices.
            UnknownUserError: If no account has this id.
        """
        validate_general(general)
        validate_market(market)
        row = self._settings.update(user_id, general, market)
        if row is None:
            raise UnknownUserError("user not found")
        return user_from_row(row)
