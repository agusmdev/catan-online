"""Add spectators

- games.spectators_allowed: the host lets people with the link watch.
- game_spectators: who opened the link to watch.
- game_trail: what everybody may know of each change of a game, for who sees it later.

Revision ID: 4556628e69b0
Revises: b7d20c4e91fa
Create Date: 2026-12-27 18:25:32.063349

"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

# revision identifiers, used by Alembic.
revision: str = "4556628e69b0"
down_revision: str | None = "b7d20c4e91fa"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.create_table(
        "game_trail",
        sa.Column("id", sa.BigInteger(), sa.Identity(always=True), nullable=False),
        sa.Column("game_id", sa.Uuid(), nullable=False),
        sa.Column(
            "at",
            sa.DateTime(timezone=True),
            server_default=sa.text("clock_timestamp()"),
            nullable=False,
        ),
        sa.Column("seq", sa.Integer(), nullable=True),
        sa.Column("news", sa.JSON(), nullable=False),
        sa.PrimaryKeyConstraint("id", name=op.f("game_trail_pkey")),
    )
    op.create_index(
        "game_trail_game_id_id_idx", "game_trail", ["game_id", "id"], unique=False
    )
    op.create_table(
        "game_spectators",
        sa.Column("game_id", sa.Uuid(), nullable=False),
        sa.Column("user_id", sa.Uuid(), nullable=False),
        sa.ForeignKeyConstraint(
            ["user_id"],
            ["user.id"],
            name=op.f("game_spectators_user_id_user_fkey"),
            ondelete="CASCADE",
        ),
        sa.PrimaryKeyConstraint(
            "game_id", "user_id", name=op.f("game_spectators_pkey")
        ),
    )
    op.create_index(
        op.f("game_spectators_user_id_idx"),
        "game_spectators",
        ["user_id"],
        unique=False,
    )
    op.add_column(
        "games",
        sa.Column(
            "spectators_allowed",
            sa.Boolean(),
            server_default=sa.text("false"),
            nullable=False,
        ),
    )


def downgrade() -> None:
    op.drop_column("games", "spectators_allowed")
    op.drop_index(op.f("game_spectators_user_id_idx"), table_name="game_spectators")
    op.drop_table("game_spectators")
    op.drop_index("game_trail_game_id_id_idx", table_name="game_trail")
    op.drop_table("game_trail")
