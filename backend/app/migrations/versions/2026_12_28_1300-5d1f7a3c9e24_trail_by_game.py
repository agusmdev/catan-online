"""the entries of a trail by their game

A look at what is new in some games must not go through the entries of all others, and
Postgres does that when it has an index on the id alone.

Revision ID: 5d1f7a3c9e24
Revises: a4e91c7d03b6
Create Date: 2026-12-28 13:00:00.000000

"""

from collections.abc import Sequence

from alembic import op

# revision identifiers, used by Alembic.
revision: str = "5d1f7a3c9e24"
down_revision: str | None = "a4e91c7d03b6"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.drop_constraint("game_trail_pkey", "game_trail", type_="primary")
    op.create_primary_key("game_trail_pkey", "game_trail", ["game_id", "id"])
    op.drop_index("game_trail_game_id_id_idx", table_name="game_trail")


def downgrade() -> None:
    op.create_index(
        "game_trail_game_id_id_idx", "game_trail", ["game_id", "id"], unique=False
    )
    op.drop_constraint("game_trail_pkey", "game_trail", type_="primary")
    op.create_primary_key("game_trail_pkey", "game_trail", ["id"])
