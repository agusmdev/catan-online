"""Add public rooms

- games.is_public: everybody finds the room in a list.

Revision ID: 8e2b6d14f7a3
Revises: 8c3e5b7f1d42
Create Date: 2026-12-28 19:30:12.418220

"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

# revision identifiers, used by Alembic.
revision: str = "8e2b6d14f7a3"
down_revision: str | None = "8c3e5b7f1d42"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.add_column(
        "games",
        sa.Column(
            "is_public", sa.Boolean(), server_default=sa.text("false"), nullable=False
        ),
    )
    op.create_index(
        "games_public_idx",
        "games",
        ["finished_at"],
        unique=False,
        postgresql_where=sa.text("is_public"),
    )


def downgrade() -> None:
    op.drop_index(
        "games_public_idx", table_name="games", postgresql_where=sa.text("is_public")
    )
    op.drop_column("games", "is_public")
