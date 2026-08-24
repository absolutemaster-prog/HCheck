"""Append-only audit log for sensitive actions.

Revision ID: 0003_audit_log
Revises: 0002_schema_hardening
"""
from alembic import op

revision = "0003_audit_log"
down_revision = "0002_schema_hardening"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.execute("""
    CREATE TABLE IF NOT EXISTS audit_events (
        id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
        occurred_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
        actor_personnel_id UUID,
        actor_employee_id VARCHAR(20),
        actor_role VARCHAR(20),
        target_personnel_id UUID,
        target_employee_id VARCHAR(20),
        action VARCHAR(64) NOT NULL,
        outcome VARCHAR(20) NOT NULL,
        object_type VARCHAR(64),
        object_id VARCHAR(64),
        metadata JSONB NOT NULL DEFAULT '{}'::jsonb,
        CONSTRAINT ck_audit_event_outcome
            CHECK (outcome IN ('success', 'failure', 'denied', 'pending'))
    );

    CREATE INDEX IF NOT EXISTS ix_audit_events_occurred_at ON audit_events(occurred_at);
    CREATE INDEX IF NOT EXISTS ix_audit_events_actor_personnel_id ON audit_events(actor_personnel_id);
    CREATE INDEX IF NOT EXISTS ix_audit_events_actor_employee_id ON audit_events(actor_employee_id);
    CREATE INDEX IF NOT EXISTS ix_audit_events_target_personnel_id ON audit_events(target_personnel_id);
    CREATE INDEX IF NOT EXISTS ix_audit_events_target_employee_id ON audit_events(target_employee_id);
    CREATE INDEX IF NOT EXISTS ix_audit_events_action ON audit_events(action);
    CREATE INDEX IF NOT EXISTS ix_audit_events_outcome ON audit_events(outcome);

    CREATE OR REPLACE FUNCTION prevent_audit_event_mutation()
    RETURNS TRIGGER AS $$
    BEGIN
        RAISE EXCEPTION 'audit_events is append-only';
    END;
    $$ LANGUAGE plpgsql;

    DROP TRIGGER IF EXISTS trg_audit_events_no_update_delete ON audit_events;
    CREATE TRIGGER trg_audit_events_no_update_delete
        BEFORE UPDATE OR DELETE ON audit_events
        FOR EACH ROW EXECUTE FUNCTION prevent_audit_event_mutation();

    DROP TRIGGER IF EXISTS trg_audit_events_no_truncate ON audit_events;
    CREATE TRIGGER trg_audit_events_no_truncate
        BEFORE TRUNCATE ON audit_events
        FOR EACH STATEMENT EXECUTE FUNCTION prevent_audit_event_mutation();
    """)


def downgrade() -> None:
    # Audit history is intentionally retained. Rollback must be an explicit
    # security-approved operation rather than silently destroying evidence.
    pass
