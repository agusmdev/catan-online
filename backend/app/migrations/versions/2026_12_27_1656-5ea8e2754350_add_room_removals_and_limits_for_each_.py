"""Add room removals and limits for each user

- room_removals: the people a host took out of a room, who cannot come back alone.
- room_attempts.user_id: a limit counts for the user first, then for the address.

Revision ID: 5ea8e2754350
Revises: 4f951952d9f2
Create Date: 2026-12-27 16:56:12.497540

"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

# revision identifiers, used by Alembic.
revision: str = "5ea8e2754350"
down_revision: str | None = "4f951952d9f2"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.create_table(
        "room_removals",
        sa.Column("room_id", sa.Uuid(), nullable=False),
        sa.Column("user_id", sa.Uuid(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(
            ["room_id"],
            ["games.id"],
            name=op.f("room_removals_room_id_games_fkey"),
            ondelete="CASCADE",
        ),
        sa.ForeignKeyConstraint(
            ["user_id"],
            ["user.id"],
            name=op.f("room_removals_user_id_user_fkey"),
            ondelete="CASCADE",
        ),
        sa.PrimaryKeyConstraint("room_id", "user_id", name=op.f("room_removals_pkey")),
    )
    op.create_index(
        op.f("room_removals_created_at_idx"),
        "room_removals",
        ["created_at"],
        unique=False,
    )
    op.create_index(
        op.f("room_removals_updated_at_idx"),
        "room_removals",
        ["updated_at"],
        unique=False,
    )
    op.create_index(
        op.f("room_removals_user_id_idx"), "room_removals", ["user_id"], unique=False
    )
    op.add_column("room_attempts", sa.Column("user_id", sa.Uuid(), nullable=True))
    op.create_index(
        "room_attempts_user_id_kind_idx",
        "room_attempts",
        ["user_id", "kind"],
        unique=False,
    )
    op.create_foreign_key(
        op.f("room_attempts_user_id_user_fkey"),
        "room_attempts",
        "user",
        ["user_id"],
        ["id"],
        ondelete="SET NULL",
    )


def downgrade() -> None:
    op.drop_constraint(
        op.f("room_attempts_user_id_user_fkey"), "room_attempts", type_="foreignkey"
    )
    op.drop_index("room_attempts_user_id_kind_idx", table_name="room_attempts")
    op.drop_column("room_attempts", "user_id")
    op.drop_index(op.f("room_removals_user_id_idx"), table_name="room_removals")
    op.drop_index(op.f("room_removals_updated_at_idx"), table_name="room_removals")
    op.drop_index(op.f("room_removals_created_at_idx"), table_name="room_removals")
    op.drop_table("room_removals")
