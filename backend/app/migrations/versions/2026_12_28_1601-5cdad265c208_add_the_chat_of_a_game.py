"""add the chat of a game, and the reason to report what somebody wrote in it

Revision ID: 5cdad265c208
Revises: 5d1f7a3c9e24
Create Date: 2026-12-28 16:01:37.919035

"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

# revision identifiers, used by Alembic.
revision: str = "5cdad265c208"
down_revision: str | None = "5d1f7a3c9e24"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    # Outside the transaction, as for the avatars. First, so that it can run again.
    with op.get_context().autocommit_block():
        op.execute(
            "ALTER TYPE report_reason ADD VALUE IF NOT EXISTS 'chat' BEFORE 'other'"
        )
    op.create_table(
        "chat_messages",
        sa.Column("id", sa.Uuid(), nullable=False),
        # No foreign key: checking one would lock the game.
        sa.Column("game_id", sa.Uuid(), nullable=False),
        sa.Column("user_id", sa.Uuid(), nullable=False),
        sa.Column("text", sa.String(length=200), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(
            ["user_id"],
            ["user.id"],
            name=op.f("chat_messages_user_id_user_fkey"),
            ondelete="CASCADE",
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("chat_messages_pkey")),
    )
    op.create_index(
        op.f("chat_messages_created_at_idx"), "chat_messages", ["created_at"]
    )
    op.create_index(
        op.f("chat_messages_updated_at_idx"), "chat_messages", ["updated_at"]
    )
    op.create_index(
        "chat_messages_game_id_created_at_idx",
        "chat_messages",
        ["game_id", "created_at", "id"],
    )
    op.create_index(
        "chat_messages_user_id_created_at_idx",
        "chat_messages",
        ["user_id", "created_at"],
    )


def downgrade() -> None:
    op.drop_table("chat_messages")
    # PostgreSQL cannot take a value out of a type, so the type is made again.
    op.execute("ALTER TYPE report_reason RENAME TO report_reason_with_chat")
    op.execute(
        "CREATE TYPE report_reason AS ENUM ('offensive_name', 'cheating', 'teaming', "
        "'stalling', 'reactions', 'other')"
    )
    op.execute(
        "ALTER TABLE player_reports ALTER COLUMN reason TYPE report_reason USING ("
        "CASE reason::text WHEN 'chat' THEN 'other' ELSE reason::text END"
        ")::report_reason"
    )
    op.execute("DROP TYPE report_reason_with_chat")
