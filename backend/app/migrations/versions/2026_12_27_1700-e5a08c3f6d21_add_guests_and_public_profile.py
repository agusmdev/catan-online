"""Add guests and the public profile

- user.avatar: one of 12 keys. Existing users get one derived from their id.
- user.display_name: 3 to 20 characters from a fixed set. Existing names are
  adapted; one that cannot be ("", "李") becomes "Jugador 1234".
- user.email: nullable, because a guest has none.
- guest_creation: the counter of the guest rate limit.

The old schema cannot hold a guest, so the downgrade gives guests the address
guest-<id>@guest.invalid (nobody can register one: the API rejects .invalid).
The upgrade turns these back into guests.

Revision ID: e5a08c3f6d21
Revises: c4f1d7a92b38
Create Date: 2026-12-27 17:00:00.000000

"""

import re
import unicodedata

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

# revision identifiers, used by Alembic.
revision = "e5a08c3f6d21"
down_revision = "c4f1d7a92b38"
branch_labels = None
depends_on = None

AVATARS = [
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
]
avatar_type = postgresql.ENUM(*AVATARS, name="avatar", create_type=False)

user_table = sa.table(
    "user",
    sa.column("id", postgresql.UUID(as_uuid=True)),
    sa.column("display_name", sa.String()),
    sa.column("avatar", avatar_type),
)

ALLOWED = re.compile("[A-Za-z0-9ÁÉÍÓÚÜÑáéíóúüñ _-]")


def _valid_name(name: str, number: int) -> str:
    # A copy of app.user.profile.display_name_from_provider: a migration must
    # not change when the app does.
    kept = ""
    for char in unicodedata.normalize("NFC", name):
        if char.isspace():
            kept += " "
        elif ALLOWED.fullmatch(char):
            kept += char
        else:
            base = unicodedata.normalize("NFKD", char)[0]
            kept += base if ALLOWED.fullmatch(base) else ""
    kept = re.sub(" +", " ", kept).strip(" ")[:20].strip(" ")
    return kept if len(kept) >= 3 else f"Jugador {1000 + number % 9000}"


def upgrade() -> None:
    avatar_type.create(op.get_bind())
    op.add_column("user", sa.Column("avatar", avatar_type, nullable=True))

    connection = op.get_bind()
    rows = connection.execute(
        sa.select(user_table.c.id, user_table.c.display_name)
    ).all()
    for user_id, name in rows:
        connection.execute(
            sa.update(user_table)
            .where(user_table.c.id == user_id)
            .values(
                display_name=_valid_name(name, user_id.int),
                avatar=AVATARS[user_id.int % len(AVATARS)],
            )
        )
    op.alter_column("user", "avatar", nullable=False)
    op.alter_column(
        "user",
        "display_name",
        type_=sa.String(20),
        existing_type=sa.String(),
        existing_nullable=False,
        server_default=None,
    )

    op.alter_column("user", "email", existing_type=sa.String(), nullable=True)
    op.execute(
        "UPDATE \"user\" SET email = NULL WHERE email = 'guest-' || id || '@guest.invalid'"
    )

    op.create_table(
        "guest_creation",
        sa.Column("id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("client_address", sa.String(), nullable=False),
        sa.Column("created_at", sa.TIMESTAMP(timezone=True), nullable=False),
        sa.Column("updated_at", sa.TIMESTAMP(timezone=True), nullable=False),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index(
        "guest_creation_client_address_idx", "guest_creation", ["client_address"]
    )
    op.create_index("guest_creation_created_at_idx", "guest_creation", ["created_at"])
    op.create_index("guest_creation_updated_at_idx", "guest_creation", ["updated_at"])


def downgrade() -> None:
    op.drop_table("guest_creation")

    op.execute(
        "UPDATE \"user\" SET email = 'guest-' || id || '@guest.invalid' WHERE email IS NULL"
    )
    op.alter_column("user", "email", existing_type=sa.String(), nullable=False)

    op.alter_column(
        "user",
        "display_name",
        type_=sa.String(),
        existing_type=sa.String(20),
        existing_nullable=False,
        server_default="",
    )
    op.drop_column("user", "avatar")
    avatar_type.drop(op.get_bind())
