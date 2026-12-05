"""Keep each chart as compact binary instead of comma-separated text.

Revision ID: 0002
Revises: 0001
"""

import sqlalchemy as sa
from alembic import op

from equicast_screener.store.chart import encode_chart

revision = "0002"
down_revision = "0001"
branch_labels = None
depends_on = None

_INSTRUMENTS = sa.table(
    "instruments",
    sa.column("symbol", sa.String()),
    sa.column("trend", sa.String()),
    sa.column("chart", sa.LargeBinary()),
)


def upgrade() -> None:
    with op.batch_alter_table("instruments") as batch:
        batch.add_column(sa.Column("chart", sa.LargeBinary()))
    connection = op.get_bind()
    rows = connection.execute(
        sa.select(_INSTRUMENTS.c.symbol, _INSTRUMENTS.c.trend).where(
            _INSTRUMENTS.c.trend.is_not(None)
        )
    ).all()
    # A text trend is carried over as it is, so no security is looked up again for its chart.
    if rows:
        connection.execute(
            sa.update(_INSTRUMENTS)
            .where(_INSTRUMENTS.c.symbol == sa.bindparam("key"))
            .values(chart=sa.bindparam("data")),
            [
                {"key": symbol, "data": encode_chart([float(v) for v in trend.split(",") if v])}
                for symbol, trend in rows
            ],
        )
    with op.batch_alter_table("instruments") as batch:
        batch.drop_column("trend")


def downgrade() -> None:
    # Charts are not turned back into text; the growth and chart are looked up again.
    with op.batch_alter_table("instruments") as batch:
        batch.add_column(sa.Column("trend", sa.String()))
        batch.drop_column("chart")
