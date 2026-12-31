"""Two players, in expansions that are for two

The old version still plays while this runs: it only makes games of 3 or more.

Revision ID: b7e2f0c4a915
Revises: d3a7c4e91b60
Create Date: 2026-12-31 04:00:00.000000

"""

from collections.abc import Sequence

from alembic import op

# revision identifiers, used by Alembic.
revision: str = "b7e2f0c4a915"
down_revision: str | None = "d3a7c4e91b60"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def _check(name: str, condition: str) -> None:
    """Every row there is fulfils it, so nothing is read under the lock."""
    op.execute(f"ALTER TABLE games ADD CONSTRAINT {name} CHECK ({condition}) NOT VALID")
    op.execute(f"ALTER TABLE games VALIDATE CONSTRAINT {name}")


def upgrade() -> None:
    op.execute("SET LOCAL lock_timeout = '5s'")
    op.drop_constraint(op.f("games_players_check"), "games", type_="check")
    _check("games_players_check", "players BETWEEN 2 AND 6")
    _check(
        "games_two_players_with_expansion_check",
        "players >= 3 OR expansion IS NOT NULL",
    )


def downgrade() -> None:
    # The old server cannot show a game of two. To delete games is not for a migration
    # to decide: this stops while there is one.
    op.execute("SET LOCAL lock_timeout = '5s'")
    op.drop_constraint(
        op.f("games_two_players_with_expansion_check"), "games", type_="check"
    )
    op.drop_constraint(op.f("games_players_check"), "games", type_="check")
    _check("games_players_check", "players BETWEEN 3 AND 6")
