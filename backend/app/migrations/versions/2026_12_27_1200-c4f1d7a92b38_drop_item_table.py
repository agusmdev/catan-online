"""Drop the item table

The template's example feature is gone. The downgrade creates the table again,
empty, as the earlier migrations left it.

Revision ID: c4f1d7a92b38
Revises: 16e70763045b
Create Date: 2026-12-27 12:00:00.000000

"""

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

# revision identifiers, used by Alembic.
revision = "c4f1d7a92b38"
down_revision = "16e70763045b"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.drop_table("item")


def downgrade() -> None:
    op.create_table(
        "item",
        sa.Column("created_at", sa.TIMESTAMP(timezone=True), nullable=False),
        sa.Column("updated_at", sa.TIMESTAMP(timezone=True), nullable=False),
        sa.Column("id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("sku", sa.String(100), nullable=True, unique=True),
        sa.Column("name", sa.String(255), nullable=False),
        sa.Column("description", sa.Text(), nullable=True),
        sa.Column("quantity", sa.Integer(), nullable=False),
        sa.Column("user_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.PrimaryKeyConstraint("id"),
        sa.ForeignKeyConstraint(
            ["user_id"], ["user.id"], name="item_user_id_fkey", ondelete="CASCADE"
        ),
    )
    op.create_index("item_created_at_idx", "item", ["created_at"])
    op.create_index("item_sku_idx", "item", ["sku"])
    op.create_index("item_updated_at_idx", "item", ["updated_at"])
    op.create_index("item_user_id_idx", "item", ["user_id"])
