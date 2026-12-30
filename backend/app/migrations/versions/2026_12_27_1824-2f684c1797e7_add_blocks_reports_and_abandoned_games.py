"""Add blocks, reports and abandoned games

- blocks: who does not want to hear from whom.
- player_reports: what players say about others in a game, for operators.
- game_seats.abandoned_at: when a person gave up a seat. Older games stay without it.

Revision ID: 2f684c1797e7
Revises: 8d1f6b3e52c7
Create Date: 2026-12-27 18:24:14.945566

"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

# revision identifiers, used by Alembic.
revision: str = "2f684c1797e7"
down_revision: str | None = "8d1f6b3e52c7"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    sa.Enum("upheld", "dismissed", name="report_outcome").create(op.get_bind())
    sa.Enum(
        "offensive_name",
        "cheating",
        "teaming",
        "stalling",
        "reactions",
        "other",
        name="report_reason",
    ).create(op.get_bind())
    op.create_table(
        "blocks",
        sa.Column("blocker_id", sa.Uuid(), nullable=False),
        sa.Column("blocked_id", sa.Uuid(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.CheckConstraint(
            "blocker_id <> blocked_id", name=op.f("blocks_two_people_check")
        ),
        sa.ForeignKeyConstraint(
            ["blocked_id"],
            ["user.id"],
            name=op.f("blocks_blocked_id_user_fkey"),
            ondelete="CASCADE",
        ),
        sa.ForeignKeyConstraint(
            ["blocker_id"],
            ["user.id"],
            name=op.f("blocks_blocker_id_user_fkey"),
            ondelete="CASCADE",
        ),
        sa.PrimaryKeyConstraint("blocker_id", "blocked_id", name=op.f("blocks_pkey")),
    )
    op.create_index(
        op.f("blocks_blocked_id_idx"), "blocks", ["blocked_id"], unique=False
    )
    op.create_index(
        op.f("blocks_created_at_idx"), "blocks", ["created_at"], unique=False
    )
    op.create_index(
        op.f("blocks_updated_at_idx"), "blocks", ["updated_at"], unique=False
    )
    op.create_table(
        "player_reports",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("game_id", sa.Uuid(), nullable=False),
        sa.Column("reporter_id", sa.Uuid(), nullable=True),
        sa.Column("reported_id", sa.Uuid(), nullable=True),
        sa.Column("reported_seat", sa.Integer(), nullable=False),
        sa.Column("reported_name", sa.String(length=20), nullable=False),
        sa.Column(
            "reason",
            postgresql.ENUM(
                "offensive_name",
                "cheating",
                "teaming",
                "stalling",
                "reactions",
                "other",
                name="report_reason",
                create_type=False,
            ),
            nullable=False,
        ),
        sa.Column("text", sa.String(length=500), nullable=True),
        sa.Column(
            "outcome",
            postgresql.ENUM(
                "upheld", "dismissed", name="report_outcome", create_type=False
            ),
            nullable=True,
        ),
        sa.Column("settled_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("note", sa.String(length=500), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.CheckConstraint(
            "(outcome IS NULL) = (settled_at IS NULL)",
            name=op.f("player_reports_settled_check"),
        ),
        sa.CheckConstraint(
            "reporter_id <> reported_id", name=op.f("player_reports_two_people_check")
        ),
        sa.ForeignKeyConstraint(
            ["game_id"], ["games.id"], name=op.f("player_reports_game_id_games_fkey")
        ),
        sa.ForeignKeyConstraint(
            ["reported_id"],
            ["user.id"],
            name=op.f("player_reports_reported_id_user_fkey"),
            ondelete="SET NULL",
        ),
        sa.ForeignKeyConstraint(
            ["reporter_id"],
            ["user.id"],
            name=op.f("player_reports_reporter_id_user_fkey"),
            ondelete="SET NULL",
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("player_reports_pkey")),
        sa.UniqueConstraint(
            "game_id",
            "reporter_id",
            "reported_id",
            name="player_reports_game_id_reporter_id_reported_id_key",
        ),
    )
    op.create_index(
        op.f("player_reports_created_at_idx"),
        "player_reports",
        ["created_at"],
        unique=False,
    )
    op.create_index(
        "player_reports_open_idx",
        "player_reports",
        ["created_at"],
        unique=False,
        postgresql_where=sa.text("outcome IS NULL"),
    )
    op.create_index(
        op.f("player_reports_reported_id_idx"),
        "player_reports",
        ["reported_id"],
        unique=False,
    )
    op.create_index(
        "player_reports_reporter_id_created_at_idx",
        "player_reports",
        ["reporter_id", "created_at"],
        unique=False,
    )
    op.create_index(
        op.f("player_reports_updated_at_idx"),
        "player_reports",
        ["updated_at"],
        unique=False,
    )
    op.add_column(
        "game_seats",
        sa.Column("abandoned_at", sa.DateTime(timezone=True), nullable=True),
    )


def downgrade() -> None:
    op.drop_column("game_seats", "abandoned_at")
    op.drop_index(op.f("player_reports_updated_at_idx"), table_name="player_reports")
    op.drop_index(
        "player_reports_reporter_id_created_at_idx", table_name="player_reports"
    )
    op.drop_index(op.f("player_reports_reported_id_idx"), table_name="player_reports")
    op.drop_index(
        "player_reports_open_idx",
        table_name="player_reports",
        postgresql_where=sa.text("outcome IS NULL"),
    )
    op.drop_index(op.f("player_reports_created_at_idx"), table_name="player_reports")
    op.drop_table("player_reports")
    op.drop_index(op.f("blocks_updated_at_idx"), table_name="blocks")
    op.drop_index(op.f("blocks_created_at_idx"), table_name="blocks")
    op.drop_index(op.f("blocks_blocked_id_idx"), table_name="blocks")
    op.drop_table("blocks")
    sa.Enum(
        "offensive_name",
        "cheating",
        "teaming",
        "stalling",
        "reactions",
        "other",
        name="report_reason",
    ).drop(op.get_bind())
    sa.Enum("upheld", "dismissed", name="report_outcome").drop(op.get_bind())
