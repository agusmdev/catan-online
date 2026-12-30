"""Add room limits and closed codes

- room_attempts: the counters of the limits on new rooms and wrong codes.
- games.closed_code: the code an ended room had, so that its link can say so.

Revision ID: 006b6f719ec8
Revises: b7d2f0c6a913
Create Date: 2026-12-27 17:50:15.283339

"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

# revision identifiers, used by Alembic.
revision: str = "006b6f719ec8"
down_revision: str | None = "b7d2f0c6a913"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    sa.Enum("create", "wrong_code", name="room_attempt_kind").create(op.get_bind())
    op.create_table(
        "room_attempts",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column(
            "kind",
            postgresql.ENUM(
                "create", "wrong_code", name="room_attempt_kind", create_type=False
            ),
            nullable=False,
        ),
        sa.Column("client_address", sa.String(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.PrimaryKeyConstraint("id", name=op.f("room_attempts_pkey")),
    )
    op.create_index(
        op.f("room_attempts_created_at_idx"),
        "room_attempts",
        ["created_at"],
        unique=False,
    )
    op.create_index(
        "room_attempts_kind_client_address_idx",
        "room_attempts",
        ["kind", "client_address"],
        unique=False,
    )
    op.create_index(
        op.f("room_attempts_updated_at_idx"),
        "room_attempts",
        ["updated_at"],
        unique=False,
    )
    op.add_column("games", sa.Column("closed_code", sa.String(length=8), nullable=True))
    op.create_index(
        op.f("games_closed_code_idx"), "games", ["closed_code"], unique=False
    )


def downgrade() -> None:
    op.drop_index(op.f("games_closed_code_idx"), table_name="games")
    op.drop_column("games", "closed_code")
    op.drop_index(op.f("room_attempts_updated_at_idx"), table_name="room_attempts")
    op.drop_index("room_attempts_kind_client_address_idx", table_name="room_attempts")
    op.drop_index(op.f("room_attempts_created_at_idx"), table_name="room_attempts")
    op.drop_table("room_attempts")
    sa.Enum("create", "wrong_code", name="room_attempt_kind").drop(op.get_bind())
