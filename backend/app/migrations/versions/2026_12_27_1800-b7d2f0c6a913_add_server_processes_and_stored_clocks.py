"""Add server processes, and what clocks, absences and ratings must store

- server_processes: which processes run, and since when each was last alive.
- games: the stopped clock is now that of `roll` too, so main_clock_left_ms gets a new
  name; whether it was raised; since when no person is connected.
- game_seats: whether the clock was raised, the newest tab and its process, when grace
  starts, the last turn with a time-out, and the rating at the start.

Existing rows keep their values. The downgrade drops the new columns and their data.

Revision ID: b7d2f0c6a913
Revises: e2503da244ca
Create Date: 2026-12-27 18:00:00.000000

"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

# revision identifiers, used by Alembic.
revision: str = "b7d2f0c6a913"
down_revision: str | None = "e2503da244ca"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None

TIMESTAMP = sa.DateTime(timezone=True)


def _replace_check(table: str, name: str, condition: str) -> None:
    op.drop_constraint(op.f(name), table, type_="check")
    op.create_check_constraint(op.f(name), table, condition)


def upgrade() -> None:
    op.create_table(
        "server_processes",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("started_at", TIMESTAMP, nullable=False),
        sa.Column("last_alive_at", TIMESTAMP, nullable=False),
        sa.PrimaryKeyConstraint("id", name=op.f("server_processes_pkey")),
    )

    op.alter_column(
        "games", "main_clock_left_ms", new_column_name="stopped_clock_left_ms"
    )
    op.add_column(
        "games",
        sa.Column(
            "stopped_clock_raised",
            sa.Boolean(),
            server_default=sa.text("false"),
            nullable=False,
        ),
    )
    op.add_column("games", sa.Column("empty_since", TIMESTAMP, nullable=True))
    _replace_check(
        "games",
        "games_waiting_check",
        "status = 'running' OR "
        "(deadline IS NULL AND awaited_seats = '{}' AND empty_since IS NULL)",
    )

    op.add_column(
        "game_seats",
        sa.Column(
            "clock_raised",
            sa.Boolean(),
            server_default=sa.text("false"),
            nullable=False,
        ),
    )
    op.add_column("game_seats", sa.Column("process_id", sa.Uuid(), nullable=True))
    op.add_column(
        "game_seats",
        sa.Column(
            "watch_number", sa.Integer(), server_default=sa.text("0"), nullable=False
        ),
    )
    op.add_column("game_seats", sa.Column("grace_starts_at", TIMESTAMP, nullable=True))
    op.add_column(
        "game_seats", sa.Column("last_timeout_turn", sa.Integer(), nullable=True)
    )
    op.add_column(
        "game_seats", sa.Column("starting_rating", sa.Integer(), nullable=True)
    )
    op.create_foreign_key(
        op.f("game_seats_process_id_server_processes_fkey"),
        "game_seats",
        "server_processes",
        ["process_id"],
        ["id"],
        ondelete="SET NULL",
    )
    op.create_index(
        "game_seats_process_id_idx",
        "game_seats",
        ["process_id"],
        postgresql_where=sa.text("process_id IS NOT NULL"),
    )
    op.create_check_constraint(
        op.f("game_seats_starting_rating_check"), "game_seats", "starting_rating >= 0"
    )
    _replace_check(
        "game_seats",
        "game_seats_control_check",
        "num_nonnulls(grace_starts_at, grace_ends_at, bot_reason) <= 1",
    )


def downgrade() -> None:
    _replace_check(
        "game_seats",
        "game_seats_control_check",
        "grace_ends_at IS NULL OR bot_reason IS NULL",
    )
    # Dropping a column also drops its index, foreign key and check.
    for column in (
        "starting_rating",
        "last_timeout_turn",
        "grace_starts_at",
        "watch_number",
        "process_id",
        "clock_raised",
    ):
        op.drop_column("game_seats", column)

    _replace_check(
        "games",
        "games_waiting_check",
        "status = 'running' OR (deadline IS NULL AND awaited_seats = '{}')",
    )
    op.drop_column("games", "empty_since")
    op.drop_column("games", "stopped_clock_raised")
    op.alter_column(
        "games", "stopped_clock_left_ms", new_column_name="main_clock_left_ms"
    )
    op.drop_table("server_processes")
