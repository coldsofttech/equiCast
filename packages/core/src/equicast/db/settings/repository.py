"""Writes of the settings of a user, in one transaction."""

from equicast.db.database import Database
from equicast.db.models import UserTable
from equicast.db.settings.general import apply_general
from equicast.db.settings.market import apply_market
from equicast.db.users import UserRow, user_row
from equicast.models.settings import GeneralSettings, MarketSettings


class SettingsRepository:
    """Store the settings of user rows."""

    def __init__(self, database: Database) -> None:
        self._database = database

    def update(
        self, user_id: int, general: GeneralSettings, market: MarketSettings
    ) -> UserRow | None:
        """Overwrite the settings and return the updated row, or ``None`` if unknown."""
        with self._database.session() as session:
            user = session.get(UserTable, user_id)
            if user is None:
                return None
            apply_general(user, general)
            apply_market(user, market)
            session.commit()
            return user_row(user)
