"""Add friends and rematches

- friendships: one row for each pair of people, with the last request between them.
- friend_codes: the code that a person gives to those who may ask them.
- room_invitations: friends invited to a waiting room.
- games.rematch_room_id: the room where the people of an ended game play again.

Revision ID: 4f951952d9f2
Revises: 006b6f719ec8
Create Date: 2026-12-27 20:25:45.834338

"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

# revision identifiers, used by Alembic.
revision: str = "4f951952d9f2"
down_revision: str | None = "006b6f719ec8"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    sa.Enum("open", "accepted", "declined", name="invitation_status").create(
        op.get_bind()
    )
    sa.Enum("asked", "friends", "ended", name="friendship_status").create(op.get_bind())
    op.create_table(
        "friend_codes",
        sa.Column("user_id", sa.Uuid(), nullable=False),
        sa.Column("code", sa.String(length=12), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(
            ["user_id"],
            ["user.id"],
            name=op.f("friend_codes_user_id_user_fkey"),
            ondelete="CASCADE",
        ),
        sa.PrimaryKeyConstraint("user_id", name=op.f("friend_codes_pkey")),
        sa.UniqueConstraint("code", name=op.f("friend_codes_code_key")),
    )
    op.create_index(
        op.f("friend_codes_created_at_idx"),
        "friend_codes",
        ["created_at"],
        unique=False,
    )
    op.create_index(
        op.f("friend_codes_updated_at_idx"),
        "friend_codes",
        ["updated_at"],
        unique=False,
    )
    op.create_table(
        "friendships",
        sa.Column("low_id", sa.Uuid(), nullable=False),
        sa.Column("high_id", sa.Uuid(), nullable=False),
        sa.Column(
            "status",
            postgresql.ENUM(
                "asked", "friends", "ended", name="friendship_status", create_type=False
            ),
            nullable=False,
        ),
        sa.Column("asked_by_id", sa.Uuid(), nullable=False),
        sa.Column("asked_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("friends_since", sa.DateTime(timezone=True), nullable=True),
        sa.Column("refused_by_id", sa.Uuid(), nullable=True),
        sa.Column("refused_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.CheckConstraint(
            "(status = 'friends') = (friends_since IS NOT NULL)",
            name=op.f("friendships_since_check"),
        ),
        sa.CheckConstraint(
            "(refused_by_id IS NULL) = (refused_at IS NULL)",
            name=op.f("friendships_refused_check"),
        ),
        sa.CheckConstraint(
            "asked_by_id IN (low_id, high_id)", name=op.f("friendships_asked_by_check")
        ),
        sa.CheckConstraint("low_id < high_id", name=op.f("friendships_pair_check")),
        sa.CheckConstraint(
            "refused_by_id IN (low_id, high_id)",
            name=op.f("friendships_refused_by_check"),
        ),
        sa.ForeignKeyConstraint(
            ["asked_by_id"],
            ["user.id"],
            name=op.f("friendships_asked_by_id_user_fkey"),
            ondelete="CASCADE",
        ),
        sa.ForeignKeyConstraint(
            ["high_id"],
            ["user.id"],
            name=op.f("friendships_high_id_user_fkey"),
            ondelete="CASCADE",
        ),
        sa.ForeignKeyConstraint(
            ["low_id"],
            ["user.id"],
            name=op.f("friendships_low_id_user_fkey"),
            ondelete="CASCADE",
        ),
        sa.ForeignKeyConstraint(
            ["refused_by_id"],
            ["user.id"],
            name=op.f("friendships_refused_by_id_user_fkey"),
            ondelete="CASCADE",
        ),
        sa.PrimaryKeyConstraint("low_id", "high_id", name=op.f("friendships_pkey")),
    )
    op.create_index(
        "friendships_asked_by_id_asked_at_idx",
        "friendships",
        ["asked_by_id", "asked_at"],
        unique=False,
    )
    op.create_index(
        op.f("friendships_created_at_idx"), "friendships", ["created_at"], unique=False
    )
    op.create_index(
        op.f("friendships_high_id_idx"), "friendships", ["high_id"], unique=False
    )
    op.create_index(
        op.f("friendships_updated_at_idx"), "friendships", ["updated_at"], unique=False
    )
    op.create_table(
        "room_invitations",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("room_id", sa.Uuid(), nullable=False),
        sa.Column("inviter_id", sa.Uuid(), nullable=False),
        sa.Column("invited_id", sa.Uuid(), nullable=False),
        sa.Column(
            "status",
            postgresql.ENUM(
                "open",
                "accepted",
                "declined",
                name="invitation_status",
                create_type=False,
            ),
            nullable=False,
        ),
        sa.Column("sent_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(
            ["invited_id"],
            ["user.id"],
            name=op.f("room_invitations_invited_id_user_fkey"),
            ondelete="CASCADE",
        ),
        sa.ForeignKeyConstraint(
            ["inviter_id"],
            ["user.id"],
            name=op.f("room_invitations_inviter_id_user_fkey"),
            ondelete="CASCADE",
        ),
        sa.ForeignKeyConstraint(
            ["room_id"],
            ["games.id"],
            name=op.f("room_invitations_room_id_games_fkey"),
            ondelete="CASCADE",
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("room_invitations_pkey")),
        sa.UniqueConstraint(
            "room_id", "invited_id", name="room_invitations_room_id_invited_id_key"
        ),
    )
    op.create_index(
        op.f("room_invitations_created_at_idx"),
        "room_invitations",
        ["created_at"],
        unique=False,
    )
    op.create_index(
        op.f("room_invitations_invited_id_idx"),
        "room_invitations",
        ["invited_id"],
        unique=False,
    )
    op.create_index(
        "room_invitations_inviter_id_sent_at_idx",
        "room_invitations",
        ["inviter_id", "sent_at"],
        unique=False,
    )
    op.create_index(
        op.f("room_invitations_updated_at_idx"),
        "room_invitations",
        ["updated_at"],
        unique=False,
    )
    op.add_column("games", sa.Column("rematch_room_id", sa.Uuid(), nullable=True))
    op.create_unique_constraint(
        op.f("games_rematch_room_id_key"), "games", ["rematch_room_id"]
    )
    op.create_foreign_key(
        op.f("games_rematch_room_id_games_fkey"),
        "games",
        "games",
        ["rematch_room_id"],
        ["id"],
        ondelete="SET NULL",
    )


def downgrade() -> None:
    op.drop_constraint(
        op.f("games_rematch_room_id_games_fkey"), "games", type_="foreignkey"
    )
    op.drop_constraint(op.f("games_rematch_room_id_key"), "games", type_="unique")
    op.drop_column("games", "rematch_room_id")
    op.drop_index(
        op.f("room_invitations_updated_at_idx"), table_name="room_invitations"
    )
    op.drop_index(
        "room_invitations_inviter_id_sent_at_idx", table_name="room_invitations"
    )
    op.drop_index(
        op.f("room_invitations_invited_id_idx"), table_name="room_invitations"
    )
    op.drop_index(
        op.f("room_invitations_created_at_idx"), table_name="room_invitations"
    )
    op.drop_table("room_invitations")
    op.drop_index(op.f("friendships_updated_at_idx"), table_name="friendships")
    op.drop_index(op.f("friendships_high_id_idx"), table_name="friendships")
    op.drop_index(op.f("friendships_created_at_idx"), table_name="friendships")
    op.drop_index("friendships_asked_by_id_asked_at_idx", table_name="friendships")
    op.drop_table("friendships")
    op.drop_index(op.f("friend_codes_updated_at_idx"), table_name="friend_codes")
    op.drop_index(op.f("friend_codes_created_at_idx"), table_name="friend_codes")
    op.drop_table("friend_codes")
    sa.Enum("asked", "friends", "ended", name="friendship_status").drop(op.get_bind())
    sa.Enum("open", "accepted", "declined", name="invitation_status").drop(
        op.get_bind()
    )
