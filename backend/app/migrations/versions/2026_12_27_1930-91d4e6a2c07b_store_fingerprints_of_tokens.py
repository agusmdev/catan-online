"""Store only fingerprints of session, password reset and verification tokens

A leak of the database, or of a backup, must not open accounts. The tokens that people
have keep working: the server looks for the SHA-256 of what they send.

Revision ID: 91d4e6a2c07b
Revises: 3f0c9b7e51d8
Create Date: 2026-12-27 19:30:00.000000

"""

from collections.abc import Sequence

from alembic import op

# revision identifiers, used by Alembic.
revision: str = "91d4e6a2c07b"
down_revision: str | None = "3f0c9b7e51d8"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None

_TABLES = ("session", "password_reset_token", "email_verification_token")


def upgrade() -> None:
    for table in _TABLES:
        # As fingerprint() in app/user/auth/tokens.py.
        op.execute(
            f"UPDATE {table} SET id = encode(sha256(convert_to(id, 'UTF8')), 'hex')"
        )


def downgrade() -> None:
    # The tokens cannot come back, so everybody signs in again.
    for table in _TABLES:
        op.execute(f"DELETE FROM {table}")
