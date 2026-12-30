"""Add counted attempts, for the limits of logins and registrations

Revision ID: 3f0c9b7e51d8
Revises: 2f684c1797e7
Create Date: 2026-12-27 19:10:00.000000

"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

# revision identifiers, used by Alembic.
revision: str = "3f0c9b7e51d8"
down_revision: str | None = "2f684c1797e7"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.create_table(
        "counted_attempt",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("key", sa.String(), nullable=False),
        sa.Column("expires_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.PrimaryKeyConstraint("id", name=op.f("counted_attempt_pkey")),
    )
    for column in ("created_at", "expires_at", "key", "updated_at"):
        op.create_index(
            op.f(f"counted_attempt_{column}_idx"),
            "counted_attempt",
            [column],
            unique=False,
        )


def downgrade() -> None:
    op.drop_table("counted_attempt")
