"""Add games_running_idx

Counting the running games must not read all that ended.

Revision ID: 91c3e5a7b0d4
Revises: 7eb88dc5bcb4
Create Date: 2026-12-27 21:40:00.000000

"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

# revision identifiers, used by Alembic.
revision: str = "91c3e5a7b0d4"
down_revision: str | None = "7eb88dc5bcb4"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.create_index(
        "games_running_idx",
        "games",
        ["id"],
        unique=False,
        postgresql_where=sa.text("status = 'running'"),
    )


def downgrade() -> None:
    op.drop_index(
        "games_running_idx",
        table_name="games",
        postgresql_where=sa.text("status = 'running'"),
    )
