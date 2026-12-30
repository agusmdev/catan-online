"""Five and six players

The old version still plays while this runs. The wider checks allow all that it writes.

Revision ID: c81e5a0f7b32
Revises: 8e2b6d14f7a3
Create Date: 2026-12-29 01:00:00.000000

"""

from collections.abc import Sequence

from alembic import op

# revision identifiers, used by Alembic.
revision: str = "c81e5a0f7b32"
down_revision: str | None = "8e2b6d14f7a3"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None

# Table, name of the check, what it says now and what it said before.
CHECKS = (
    ("games", "players", "players BETWEEN 3 AND 6", "players IN (3, 4)"),
    ("game_seats", "seat", "seat BETWEEN 0 AND 5", "seat BETWEEN 0 AND 3"),
    ("game_seats", "place", "place BETWEEN 1 AND 6", "place BETWEEN 1 AND 4"),
    ("game_moves", "seat", "seat BETWEEN 0 AND 5", "seat BETWEEN 0 AND 3"),
)

# In the order of a move: first the game, then its seats and its moves. Everybody else waits
# behind this for the games, so it gives up after a moment and lets them go first.
_LOCK = """
DO $$
BEGIN
    FOR attempt IN 1..100 LOOP
        BEGIN
            LOCK TABLE games, game_seats, game_moves IN ACCESS EXCLUSIVE MODE;
            RETURN;
        EXCEPTION WHEN lock_not_available THEN
            PERFORM pg_sleep(0.2);
        END;
    END LOOP;
    RAISE lock_not_available USING MESSAGE = 'the games are never free';
END $$
"""


def _lock() -> None:
    op.execute("SET LOCAL statement_timeout = '60s'")
    op.execute("SET LOCAL lock_timeout = '200ms'")
    op.execute(_LOCK)


def _replace(table: str, name: str, condition: str) -> None:
    op.drop_constraint(op.f(f"{table}_{name}_check"), table, type_="check")
    op.create_check_constraint(op.f(f"{table}_{name}_check"), table, condition)


def upgrade() -> None:
    # Outside the transaction: a value added inside it cannot be used before it ends.
    with op.get_context().autocommit_block():
        for colour in ("green", "brown"):
            op.execute(f"ALTER TYPE colour ADD VALUE IF NOT EXISTS '{colour}'")
    _lock()
    for table, name, now, _ in CHECKS:
        _replace(table, name, now)


def downgrade() -> None:
    # It stops here, and changes nothing, while there is a game of 5 or 6: the old
    # server cannot show one, and to delete games is not for a migration to decide.
    _lock()
    for table, name, _, before in CHECKS:
        _replace(table, name, before)
    # PostgreSQL cannot take a value out of a type, so the type is made again.
    op.execute("ALTER TYPE colour RENAME TO colour_with_new")
    op.execute("CREATE TYPE colour AS ENUM ('blue', 'red', 'orange', 'white')")
    op.execute(
        "ALTER TABLE game_seats ALTER COLUMN colour TYPE colour "
        "USING colour::text::colour"
    )
    op.execute("DROP TYPE colour_with_new")
