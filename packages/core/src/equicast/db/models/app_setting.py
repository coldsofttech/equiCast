"""The ``app_settings`` table."""

from sqlalchemy.orm import Mapped, mapped_column

from equicast.db.models.base import Base


class AppSettingTable(Base):
    """The ``app_settings`` table: settings that belong to the app, not to an account."""

    __tablename__ = "app_settings"

    key: Mapped[str] = mapped_column(primary_key=True)
    value: Mapped[str]
