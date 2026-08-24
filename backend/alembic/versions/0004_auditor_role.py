"""Add dedicated read-only auditor role.

Revision ID: 0004_auditor_role
Revises: 0003_audit_log
"""
from alembic import op

revision = "0004_auditor_role"
down_revision = "0003_audit_log"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.execute("""
    ALTER TABLE personnel DROP CONSTRAINT IF EXISTS ck_personnel_role;
    ALTER TABLE personnel
        ADD CONSTRAINT ck_personnel_role
        CHECK (role IN ('employee', 'admin', 'auditor'));
    """)


def downgrade() -> None:
    op.execute("""
    UPDATE personnel SET role = 'employee' WHERE role = 'auditor';
    ALTER TABLE personnel DROP CONSTRAINT IF EXISTS ck_personnel_role;
    ALTER TABLE personnel
        ADD CONSTRAINT ck_personnel_role
        CHECK (role IN ('employee', 'admin'));
    """)
