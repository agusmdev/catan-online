"""Add the outbox of emails

Revision ID: 5c1e7f40a9d2
Revises: 4556628e69b0
Create Date: 2026-12-28 00:42:48.914457

"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

# revision identifiers, used by Alembic.
revision: str = "5c1e7f40a9d2"
down_revision: str | None = "4556628e69b0"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.create_table(
        "outgoing_email",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("user_id", sa.Uuid(), nullable=False),
        sa.Column("kind", sa.String(), nullable=False),
        sa.Column("recipient", sa.String(), nullable=False),
        sa.Column("attempts", sa.Integer(), nullable=False),
        sa.Column("next_try_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("taken_until", sa.DateTime(timezone=True), nullable=True),
        sa.Column("outcome", sa.String(), nullable=True),
        sa.Column("expires_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(
            ["user_id"],
            ["user.id"],
            name=op.f("outgoing_email_user_id_user_fkey"),
            ondelete="CASCADE",
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("outgoing_email_pkey")),
    )
    for column in (
        "created_at",
        "expires_at",
        "next_try_at",
        "recipient",
        "taken_until",
        "updated_at",
        "user_id",
    ):
        op.create_index(
            op.f(f"outgoing_email_{column}_idx"),
            "outgoing_email",
            [column],
            unique=False,
        )


def downgrade() -> None:
    op.drop_table("outgoing_email")
