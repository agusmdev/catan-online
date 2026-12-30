"""Add sign-in with a provider

- oauth_attempt: a sign-in that a browser started. It works once, for ten minutes.
- oauth_identity: the account at the provider that opens a user.

Revision ID: 7eb88dc5bcb4
Revises: 5cd09ee5ccb8
Create Date: 2026-12-27 17:46:21.598024

"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

# revision identifiers, used by Alembic.
revision: str = "7eb88dc5bcb4"
down_revision: str | None = "5cd09ee5ccb8"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.create_table(
        "oauth_attempt",
        sa.Column("id", sa.String(), nullable=False),
        sa.Column("browser", sa.String(), nullable=False),
        sa.Column("provider", sa.String(), nullable=False),
        sa.Column("nonce", sa.String(), nullable=False),
        sa.Column("code_verifier", sa.String(), nullable=False),
        sa.Column("guest_id", sa.Uuid(), nullable=True),
        sa.Column("keep_guest", sa.Boolean(), nullable=False),
        sa.Column("redirect", sa.String(), nullable=True),
        sa.Column("expires_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(
            ["guest_id"],
            ["user.id"],
            name=op.f("oauth_attempt_guest_id_user_fkey"),
            ondelete="CASCADE",
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("oauth_attempt_pkey")),
    )
    op.create_index(
        op.f("oauth_attempt_created_at_idx"),
        "oauth_attempt",
        ["created_at"],
        unique=False,
    )
    op.create_index(
        op.f("oauth_attempt_expires_at_idx"),
        "oauth_attempt",
        ["expires_at"],
        unique=False,
    )
    op.create_index(
        op.f("oauth_attempt_guest_id_idx"), "oauth_attempt", ["guest_id"], unique=False
    )
    op.create_index(
        op.f("oauth_attempt_updated_at_idx"),
        "oauth_attempt",
        ["updated_at"],
        unique=False,
    )
    op.create_table(
        "oauth_identity",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("provider", sa.String(), nullable=False),
        sa.Column("subject", sa.String(), nullable=False),
        sa.Column("user_id", sa.Uuid(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(
            ["user_id"],
            ["user.id"],
            name=op.f("oauth_identity_user_id_user_fkey"),
            ondelete="CASCADE",
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("oauth_identity_pkey")),
        sa.UniqueConstraint(
            "provider", "subject", name=op.f("oauth_identity_provider_key")
        ),
        sa.UniqueConstraint(
            "user_id", "provider", name=op.f("oauth_identity_user_id_key")
        ),
    )
    op.create_index(
        op.f("oauth_identity_created_at_idx"),
        "oauth_identity",
        ["created_at"],
        unique=False,
    )
    op.create_index(
        op.f("oauth_identity_updated_at_idx"),
        "oauth_identity",
        ["updated_at"],
        unique=False,
    )


def downgrade() -> None:
    op.drop_index(op.f("oauth_identity_updated_at_idx"), table_name="oauth_identity")
    op.drop_index(op.f("oauth_identity_created_at_idx"), table_name="oauth_identity")
    op.drop_table("oauth_identity")
    op.drop_index(op.f("oauth_attempt_updated_at_idx"), table_name="oauth_attempt")
    op.drop_index(op.f("oauth_attempt_guest_id_idx"), table_name="oauth_attempt")
    op.drop_index(op.f("oauth_attempt_expires_at_idx"), table_name="oauth_attempt")
    op.drop_index(op.f("oauth_attempt_created_at_idx"), table_name="oauth_attempt")
    op.drop_table("oauth_attempt")
