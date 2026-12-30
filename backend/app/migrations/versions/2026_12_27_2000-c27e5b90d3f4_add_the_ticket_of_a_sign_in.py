"""Add the ticket that a sign-in with a provider gives back to its page

Revision ID: c27e5b90d3f4
Revises: 91d4e6a2c07b
Create Date: 2026-12-27 20:00:00.000000

"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

# revision identifiers, used by Alembic.
revision: str = "c27e5b90d3f4"
down_revision: str | None = "91d4e6a2c07b"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.add_column("oauth_attempt", sa.Column("ticket", sa.String(), nullable=True))


def downgrade() -> None:
    op.drop_column("oauth_attempt", "ticket")
