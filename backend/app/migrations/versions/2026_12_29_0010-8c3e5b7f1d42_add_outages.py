"""the times without any server process, and which of them a game got back

The old version still plays while this runs, and needs neither: it does not name the new
columns, and their value for its rows is right.

Revision ID: 8c3e5b7f1d42
Revises: 5cdad265c208
Create Date: 2026-12-29 00:10:00.000000

"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

# revision identifiers, used by Alembic.
revision: str = "8c3e5b7f1d42"
down_revision: str | None = "5cdad265c208"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


# In the order of somebody who sits down: first the game, then their server process. The
# other way round the two would wait for each other. Everybody else waits behind this for
# the games, so it gives up after a moment and lets them go first.
_LOCK = """
DO $$
BEGIN
    FOR attempt IN 1..100 LOOP
        BEGIN
            LOCK TABLE games IN ACCESS EXCLUSIVE MODE;
            LOCK TABLE server_processes IN ACCESS EXCLUSIVE MODE;
            RETURN;
        EXCEPTION WHEN lock_not_available THEN
            PERFORM pg_sleep(0.2);
        END;
    END LOOP;
    RAISE lock_not_available USING MESSAGE = 'the games are never free';
END $$
"""


def upgrade() -> None:
    op.execute("SET LOCAL statement_timeout = '60s'")
    op.execute("SET LOCAL lock_timeout = '200ms'")
    op.execute(_LOCK)
    op.create_table(
        "outages",
        sa.Column("id", sa.Integer(), sa.Identity(always=True), nullable=False),
        sa.Column("began_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("ended_at", sa.DateTime(timezone=True), nullable=False),
        sa.PrimaryKeyConstraint("id", name=op.f("outages_pkey")),
    )
    op.add_column(
        "server_processes",
        sa.Column(
            "has_left", sa.Boolean(), server_default=sa.text("false"), nullable=False
        ),
    )
    op.add_column("games", sa.Column("outage_id", sa.Integer(), nullable=True))


def downgrade() -> None:
    op.drop_column("games", "outage_id")
    op.drop_column("server_processes", "has_left")
    op.drop_table("outages")
