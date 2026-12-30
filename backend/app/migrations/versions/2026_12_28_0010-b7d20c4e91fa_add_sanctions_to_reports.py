"""Add to a report what the operator did to the account

Revision ID: b7d20c4e91fa
Revises: c27e5b90d3f4
Create Date: 2026-12-28 00:10:00.000000

"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

# revision identifiers, used by Alembic.
revision: str = "b7d20c4e91fa"
down_revision: str | None = "c27e5b90d3f4"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    for name in ("renamed_at", "deactivated_at"):
        op.add_column(
            "player_reports",
            sa.Column(name, sa.DateTime(timezone=True), nullable=True),
        )
    op.create_check_constraint(
        op.f("player_reports_sanctions_check"),
        "player_reports",
        "(renamed_at IS NULL AND deactivated_at IS NULL) "
        "OR outcome IS NOT DISTINCT FROM 'upheld'",
    )


def downgrade() -> None:
    op.drop_constraint(
        op.f("player_reports_sanctions_check"), "player_reports", type_="check"
    )
    op.drop_column("player_reports", "deactivated_at")
    op.drop_column("player_reports", "renamed_at")
