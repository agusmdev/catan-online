"""Add games, seats, moves and ratings

New tables only: existing rows do not change. State, config and moves are JSON,
not JSONB, because JSONB reorders keys and the engine compares bytes.

Revision ID: e2503da244ca
Revises: e5a08c3f6d21
Create Date: 2026-12-27 13:35:37.933181

"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

# revision identifiers, used by Alembic.
revision: str = "e2503da244ca"
down_revision: str | None = "e5a08c3f6d21"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    sa.Enum("player", "timer", "bot", name="move_origin").create(op.get_bind())
    sa.Enum("finished", "abandoned", "replaced_by_bot", name="seat_outcome").create(
        op.get_bind()
    )
    sa.Enum("disconnected", "idle", "left", name="bot_reason").create(op.get_bind())
    sa.Enum("blue", "red", "orange", "white", name="colour").create(op.get_bind())
    sa.Enum("easy", "medium", "hard", name="bot_level").create(op.get_bind())
    sa.Enum("fixed", "variable", name="board_mode").create(op.get_bind())
    sa.Enum("private", "ranked", name="game_kind").create(op.get_bind())
    sa.Enum("lobby", "running", "finished", "aborted", name="game_status").create(
        op.get_bind()
    )
    op.create_table(
        "games",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column(
            "status",
            postgresql.ENUM(
                "lobby",
                "running",
                "finished",
                "aborted",
                name="game_status",
                create_type=False,
            ),
            nullable=False,
        ),
        sa.Column(
            "kind",
            postgresql.ENUM("private", "ranked", name="game_kind", create_type=False),
            nullable=False,
        ),
        sa.Column("invite_code", sa.String(length=8), nullable=True),
        sa.Column("host_id", sa.Uuid(), nullable=True),
        sa.Column(
            "board",
            postgresql.ENUM("fixed", "variable", name="board_mode", create_type=False),
            nullable=False,
        ),
        sa.Column("players", sa.SmallInteger(), nullable=False),
        sa.Column("turn_seconds", sa.SmallInteger(), nullable=True),
        sa.Column(
            "bots",
            postgresql.ENUM(
                "easy", "medium", "hard", name="bot_level", create_type=False
            ),
            nullable=True,
        ),
        sa.Column("version", sa.Integer(), nullable=False),
        sa.Column("rules_version", sa.SmallInteger(), nullable=True),
        sa.Column("config", sa.JSON(), nullable=True),
        sa.Column("initial_entropy", sa.LargeBinary(), nullable=True),
        sa.Column("state", sa.JSON(), nullable=True),
        sa.Column("seq", sa.Integer(), nullable=False),
        sa.Column("awaited_seats", sa.ARRAY(sa.SmallInteger()), nullable=False),
        sa.Column("deadline", sa.DateTime(timezone=True), nullable=True),
        sa.Column("main_clock_left_ms", sa.Integer(), nullable=True),
        sa.Column("started_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("finished_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("winner_seat", sa.SmallInteger(), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.CheckConstraint(
            "(status = 'finished') = (winner_seat IS NOT NULL)",
            name=op.f("games_winner_check"),
        ),
        sa.CheckConstraint(
            "(status IN ('finished', 'aborted')) = (finished_at IS NOT NULL)",
            name=op.f("games_ended_check"),
        ),
        sa.CheckConstraint(
            "invite_code IS NULL OR status IN ('lobby', 'running')",
            name=op.f("games_invite_code_check"),
        ),
        sa.CheckConstraint(
            "status = 'running' OR (deadline IS NULL AND awaited_seats = '{}')",
            name=op.f("games_waiting_check"),
        ),
        sa.CheckConstraint(
            "status NOT IN ('running', 'finished') OR (rules_version IS NOT NULL AND config IS NOT NULL AND initial_entropy IS NOT NULL AND state IS NOT NULL AND started_at IS NOT NULL)",
            name=op.f("games_started_check"),
        ),
        sa.CheckConstraint("players IN (3, 4)", name=op.f("games_players_check")),
        sa.CheckConstraint("seq >= 0", name=op.f("games_seq_check")),
        sa.CheckConstraint("turn_seconds > 0", name=op.f("games_turn_seconds_check")),
        sa.CheckConstraint("version >= 1", name=op.f("games_version_check")),
        sa.CheckConstraint(
            "winner_seat BETWEEN 0 AND players - 1",
            name=op.f("games_winner_seat_check"),
        ),
        sa.ForeignKeyConstraint(
            ["host_id"],
            ["user.id"],
            name=op.f("games_host_id_user_fkey"),
            ondelete="SET NULL",
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("games_pkey")),
        sa.UniqueConstraint("invite_code", name=op.f("games_invite_code_key")),
    )
    op.create_index(op.f("games_created_at_idx"), "games", ["created_at"], unique=False)
    op.create_index(
        "games_deadline_idx",
        "games",
        ["deadline"],
        unique=False,
        postgresql_where=sa.text("deadline IS NOT NULL"),
    )
    op.create_index(op.f("games_host_id_idx"), "games", ["host_id"], unique=False)
    op.create_index(op.f("games_updated_at_idx"), "games", ["updated_at"], unique=False)
    op.create_table(
        "ratings",
        sa.Column("user_id", sa.Uuid(), nullable=False),
        sa.Column("rating", sa.Integer(), nullable=False),
        sa.Column("games_played", sa.Integer(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.CheckConstraint("rating >= 0", name=op.f("ratings_rating_check")),
        sa.ForeignKeyConstraint(
            ["user_id"],
            ["user.id"],
            name=op.f("ratings_user_id_user_fkey"),
            ondelete="CASCADE",
        ),
        sa.PrimaryKeyConstraint("user_id", name=op.f("ratings_pkey")),
    )
    op.create_index(
        op.f("ratings_created_at_idx"), "ratings", ["created_at"], unique=False
    )
    op.create_index(
        "ratings_leaderboard_idx",
        "ratings",
        [sa.literal_column("rating DESC"), "user_id"],
        unique=False,
    )
    op.create_index(
        op.f("ratings_updated_at_idx"), "ratings", ["updated_at"], unique=False
    )
    op.create_table(
        "game_moves",
        sa.Column("game_id", sa.Uuid(), nullable=False),
        sa.Column("seq", sa.Integer(), autoincrement=False, nullable=False),
        sa.Column("seat", sa.SmallInteger(), nullable=False),
        sa.Column(
            "origin",
            postgresql.ENUM(
                "player", "timer", "bot", name="move_origin", create_type=False
            ),
            nullable=False,
        ),
        sa.Column("client_move_id", sa.Uuid(), nullable=True),
        sa.Column("move", sa.JSON(), nullable=False),
        sa.Column("entropy", sa.LargeBinary(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.CheckConstraint(
            "(origin = 'player') = (client_move_id IS NOT NULL)",
            name=op.f("game_moves_client_move_id_check"),
        ),
        sa.CheckConstraint("seat BETWEEN 0 AND 3", name=op.f("game_moves_seat_check")),
        sa.CheckConstraint("seq >= 1", name=op.f("game_moves_seq_check")),
        sa.ForeignKeyConstraint(
            ["game_id"], ["games.id"], name=op.f("game_moves_game_id_games_fkey")
        ),
        sa.PrimaryKeyConstraint("game_id", "seq", name=op.f("game_moves_pkey")),
        sa.UniqueConstraint(
            "game_id", "seat", "client_move_id", name="game_moves_client_move_id_key"
        ),
    )
    op.create_table(
        "game_seats",
        sa.Column("game_id", sa.Uuid(), nullable=False),
        sa.Column("seat", sa.SmallInteger(), autoincrement=False, nullable=False),
        sa.Column("user_id", sa.Uuid(), nullable=True),
        sa.Column(
            "bot_level",
            postgresql.ENUM(
                "easy", "medium", "hard", name="bot_level", create_type=False
            ),
            nullable=True,
        ),
        sa.Column(
            "colour",
            postgresql.ENUM(
                "blue", "red", "orange", "white", name="colour", create_type=False
            ),
            nullable=True,
        ),
        sa.Column("ready", sa.Boolean(), nullable=False),
        sa.Column("clock_total_ms", sa.Integer(), nullable=True),
        sa.Column("clock_deadline", sa.DateTime(timezone=True), nullable=True),
        sa.Column("clock_left_ms", sa.Integer(), nullable=True),
        sa.Column(
            "bot_reason",
            postgresql.ENUM(
                "disconnected", "idle", "left", name="bot_reason", create_type=False
            ),
            nullable=True,
        ),
        sa.Column("grace_ends_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("grace_used_ms", sa.Integer(), nullable=False),
        sa.Column("timeouts_in_row", sa.SmallInteger(), nullable=False),
        sa.Column("last_rejection", sa.JSON(), nullable=True),
        sa.Column("points", sa.SmallInteger(), nullable=True),
        sa.Column("place", sa.SmallInteger(), nullable=True),
        sa.Column(
            "outcome",
            postgresql.ENUM(
                "finished",
                "abandoned",
                "replaced_by_bot",
                name="seat_outcome",
                create_type=False,
            ),
            nullable=True,
        ),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.CheckConstraint(
            "grace_ends_at IS NULL OR bot_reason IS NULL",
            name=op.f("game_seats_control_check"),
        ),
        sa.CheckConstraint(
            "grace_used_ms >= 0", name=op.f("game_seats_grace_used_ms_check")
        ),
        sa.CheckConstraint(
            "num_nonnulls(clock_deadline, clock_left_ms) = num_nonnulls(clock_total_ms)",
            name=op.f("game_seats_clock_check"),
        ),
        sa.CheckConstraint(
            "place BETWEEN 1 AND 4", name=op.f("game_seats_place_check")
        ),
        sa.CheckConstraint("seat BETWEEN 0 AND 3", name=op.f("game_seats_seat_check")),
        sa.CheckConstraint(
            "user_id IS NULL OR bot_level IS NULL",
            name=op.f("game_seats_occupant_check"),
        ),
        sa.ForeignKeyConstraint(
            ["game_id"],
            ["games.id"],
            name=op.f("game_seats_game_id_games_fkey"),
            ondelete="CASCADE",
        ),
        sa.ForeignKeyConstraint(
            ["user_id"],
            ["user.id"],
            name=op.f("game_seats_user_id_user_fkey"),
            ondelete="SET NULL",
        ),
        sa.PrimaryKeyConstraint("game_id", "seat", name=op.f("game_seats_pkey")),
        sa.UniqueConstraint("game_id", "colour", name="game_seats_game_id_colour_key"),
        sa.UniqueConstraint(
            "user_id", "game_id", name="game_seats_user_id_game_id_key"
        ),
    )
    op.create_index(
        op.f("game_seats_created_at_idx"), "game_seats", ["created_at"], unique=False
    )
    op.create_index(
        op.f("game_seats_updated_at_idx"), "game_seats", ["updated_at"], unique=False
    )
    op.create_table(
        "rating_changes",
        sa.Column("game_id", sa.Uuid(), nullable=False),
        sa.Column("user_id", sa.Uuid(), nullable=False),
        sa.Column("rating_before", sa.Integer(), nullable=False),
        sa.Column("rating_after", sa.Integer(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.CheckConstraint(
            "rating_before >= 0 AND rating_after >= 0",
            name=op.f("rating_changes_rating_check"),
        ),
        sa.ForeignKeyConstraint(
            ["game_id"], ["games.id"], name=op.f("rating_changes_game_id_games_fkey")
        ),
        sa.ForeignKeyConstraint(
            ["user_id"],
            ["user.id"],
            name=op.f("rating_changes_user_id_user_fkey"),
            ondelete="CASCADE",
        ),
        sa.PrimaryKeyConstraint("game_id", "user_id", name=op.f("rating_changes_pkey")),
    )
    op.create_index(
        op.f("rating_changes_user_id_idx"), "rating_changes", ["user_id"], unique=False
    )


def downgrade() -> None:
    op.drop_index(op.f("rating_changes_user_id_idx"), table_name="rating_changes")
    op.drop_table("rating_changes")
    op.drop_index(op.f("game_seats_updated_at_idx"), table_name="game_seats")
    op.drop_index(op.f("game_seats_created_at_idx"), table_name="game_seats")
    op.drop_table("game_seats")
    op.drop_table("game_moves")
    op.drop_index(op.f("ratings_updated_at_idx"), table_name="ratings")
    op.drop_index("ratings_leaderboard_idx", table_name="ratings")
    op.drop_index(op.f("ratings_created_at_idx"), table_name="ratings")
    op.drop_table("ratings")
    op.drop_index(op.f("games_updated_at_idx"), table_name="games")
    op.drop_index(op.f("games_host_id_idx"), table_name="games")
    op.drop_index(
        "games_deadline_idx",
        table_name="games",
        postgresql_where=sa.text("deadline IS NOT NULL"),
    )
    op.drop_index(op.f("games_created_at_idx"), table_name="games")
    op.drop_table("games")
    sa.Enum("lobby", "running", "finished", "aborted", name="game_status").drop(
        op.get_bind()
    )
    sa.Enum("private", "ranked", name="game_kind").drop(op.get_bind())
    sa.Enum("fixed", "variable", name="board_mode").drop(op.get_bind())
    sa.Enum("easy", "medium", "hard", name="bot_level").drop(op.get_bind())
    sa.Enum("blue", "red", "orange", "white", name="colour").drop(op.get_bind())
    sa.Enum("disconnected", "idle", "left", name="bot_reason").drop(op.get_bind())
    sa.Enum("finished", "abandoned", "replaced_by_bot", name="seat_outcome").drop(
        op.get_bind()
    )
    sa.Enum("player", "timer", "bot", name="move_origin").drop(op.get_bind())
