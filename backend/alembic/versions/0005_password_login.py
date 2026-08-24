"""Add employee password login fields.

Revision ID: 0005_password_login
Revises: 0004_auditor_role
"""
from alembic import op

revision = "0005_password_login"
down_revision = "0004_auditor_role"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.execute("""
    ALTER TABLE personnel
        ADD COLUMN IF NOT EXISTS password_hash VARCHAR(255),
        ADD COLUMN IF NOT EXISTS password_must_change BOOLEAN NOT NULL DEFAULT FALSE,
        ADD COLUMN IF NOT EXISTS password_failed_attempts INTEGER NOT NULL DEFAULT 0,
        ADD COLUMN IF NOT EXISTS password_locked_until TIMESTAMP,
        ADD COLUMN IF NOT EXISTS password_changed_at TIMESTAMP;
    """)


def downgrade() -> None:
    op.execute("""
    ALTER TABLE personnel
        DROP COLUMN IF EXISTS password_changed_at,
        DROP COLUMN IF EXISTS password_locked_until,
        DROP COLUMN IF EXISTS password_failed_attempts,
        DROP COLUMN IF EXISTS password_must_change,
        DROP COLUMN IF EXISTS password_hash;
    """)
