"""Add expansions to games

The old version still plays while this runs: it leaves the column empty, which is the
base game.

Revision ID: d3a7c4e91b60
Revises: c81e5a0f7b32
Create Date: 2026-12-31 01:00:00.000000

"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

# revision identifiers, used by Alembic.
revision: str = "d3a7c4e91b60"
down_revision: str | None = "c81e5a0f7b32"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.execute("SET LOCAL lock_timeout = '5s'")
    op.add_column("games", sa.Column("expansion", sa.JSON(), nullable=True))
    # Every row there is fulfils it, so nothing has to be read under the lock.
    op.execute(
        "ALTER TABLE games ADD CONSTRAINT games_ranked_without_expansion_check "
        "CHECK (expansion IS NULL OR kind = 'private') NOT VALID"
    )
    op.execute(
        "ALTER TABLE games VALIDATE CONSTRAINT games_ranked_without_expansion_check"
    )


def downgrade() -> None:
    # Before the column goes: the old server would show such a game as the base game and
    # could not replay it. To delete games is not for a migration to decide.
    op.execute(
        "DO $$ BEGIN IF EXISTS (SELECT FROM games WHERE expansion IS NOT NULL) THEN "
        "RAISE 'there are games with an expansion'; END IF; END $$"
    )
    op.drop_constraint(
        op.f("games_ranked_without_expansion_check"), "games", type_="check"
    )
    op.drop_column("games", "expansion")
