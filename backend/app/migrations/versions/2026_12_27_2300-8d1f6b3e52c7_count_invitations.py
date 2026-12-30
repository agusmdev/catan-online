"""Count invitations to a room, which have a limit per hour like new rooms

Revision ID: 8d1f6b3e52c7
Revises: 91c3e5a7b0d4
Create Date: 2026-12-27 23:00:00.000000

"""

from collections.abc import Sequence

from alembic import op

# revision identifiers, used by Alembic.
revision: str = "8d1f6b3e52c7"
down_revision: str | None = "91c3e5a7b0d4"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.execute("ALTER TYPE room_attempt_kind ADD VALUE IF NOT EXISTS 'invite'")


def downgrade() -> None:
    # Postgres cannot take a value out of a type, so make the type again.
    op.execute("DELETE FROM room_attempts WHERE kind = 'invite'")
    op.execute("ALTER TYPE room_attempt_kind RENAME TO room_attempt_kind_old")
    op.execute("CREATE TYPE room_attempt_kind AS ENUM ('create', 'wrong_code')")
    op.execute(
        "ALTER TABLE room_attempts ALTER COLUMN kind TYPE room_attempt_kind "
        "USING kind::text::room_attempt_kind"
    )
    op.execute("DROP TYPE room_attempt_kind_old")
