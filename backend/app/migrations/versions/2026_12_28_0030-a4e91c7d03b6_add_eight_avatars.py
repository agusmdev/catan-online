"""Add eight avatars

Revision ID: a4e91c7d03b6
Revises: 5c1e7f40a9d2
Create Date: 2026-12-28 00:30:00.000000

"""

from collections.abc import Sequence

from alembic import op

# revision identifiers, used by Alembic.
revision: str = "a4e91c7d03b6"
down_revision: str | None = "5c1e7f40a9d2"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None

OLD = (
    "lion",
    "eagle",
    "tower",
    "wolf",
    "stag",
    "boar",
    "bear",
    "griffin",
    "dragon",
    "horse",
    "ship",
    "oak",
)
NEW = ("fox", "owl", "hare", "cat", "badger", "frog", "goose", "ram")


def upgrade() -> None:
    # Outside the transaction: a value added inside it cannot be used before it ends.
    with op.get_context().autocommit_block():
        for avatar in NEW:
            op.execute(f"ALTER TYPE avatar ADD VALUE IF NOT EXISTS '{avatar}'")


def downgrade() -> None:
    # PostgreSQL cannot take a value out of a type, so the type is made again. Who has a
    # new avatar gets the lion.
    old = ", ".join(f"'{avatar}'" for avatar in OLD)
    op.execute("ALTER TYPE avatar RENAME TO avatar_with_new")
    op.execute(f"CREATE TYPE avatar AS ENUM ({old})")
    op.execute(
        'ALTER TABLE "user" ALTER COLUMN avatar TYPE avatar USING ('
        f"CASE WHEN avatar::text IN ({old}) THEN avatar::text ELSE 'lion' END)::avatar"
    )
    op.execute("DROP TYPE avatar_with_new")
