"""Idempotent hardening for legacy databases.

Revision ID: 0002_schema_hardening
Revises: 0001_baseline
"""
from alembic import op

revision = "0002_schema_hardening"
down_revision = "0001_baseline"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.execute("""
    CREATE INDEX IF NOT EXISTS idx_personnel_department ON personnel(department);
    CREATE INDEX IF NOT EXISTS idx_personnel_full_name ON personnel(full_name);
    CREATE INDEX IF NOT EXISTS idx_vaccination_employee_id ON vaccination_records(employee_id);
    CREATE INDEX IF NOT EXISTS idx_vaccination_vaccine_name ON vaccination_records(vaccine_name);
    CREATE INDEX IF NOT EXISTS idx_vaccination_date ON vaccination_records(date_administered);
    CREATE INDEX IF NOT EXISTS idx_immunity_employee_id ON immunity_records(employee_id);
    CREATE INDEX IF NOT EXISTS idx_immunity_disease_name ON immunity_records(disease_name);
    CREATE INDEX IF NOT EXISTS idx_campaign_status ON vaccine_campaigns(status);
    CREATE INDEX IF NOT EXISTS idx_campaign_start_date ON vaccine_campaigns(start_date);
    CREATE INDEX IF NOT EXISTS idx_survey_campaign_id ON vaccine_survey_responses(campaign_id);
    CREATE INDEX IF NOT EXISTS idx_survey_employee_id ON vaccine_survey_responses(employee_id);
    CREATE INDEX IF NOT EXISTS idx_auth_sessions_token_hash ON auth_sessions(token_hash);
    CREATE INDEX IF NOT EXISTS idx_auth_sessions_personnel_id ON auth_sessions(personnel_id);
    CREATE INDEX IF NOT EXISTS idx_auth_sessions_expires_at ON auth_sessions(expires_at);
    CREATE INDEX IF NOT EXISTS idx_oauth_login_states_flow_hash ON oauth_login_states(flow_hash);
    CREATE INDEX IF NOT EXISTS idx_oauth_login_states_expires_at ON oauth_login_states(expires_at);
    CREATE INDEX IF NOT EXISTS idx_account_bindings_ticket_hash ON account_bindings(ticket_hash);
    CREATE INDEX IF NOT EXISTS idx_account_bindings_expires_at ON account_bindings(expires_at);

    CREATE OR REPLACE FUNCTION update_updated_at() RETURNS TRIGGER AS $$
    BEGIN NEW.updated_at = CURRENT_TIMESTAMP; RETURN NEW; END; $$ LANGUAGE plpgsql;
    DROP TRIGGER IF EXISTS trg_personnel_updated_at ON personnel;
    DROP TRIGGER IF EXISTS trg_vaccination_records_updated_at ON vaccination_records;
    DROP TRIGGER IF EXISTS trg_immunity_records_updated_at ON immunity_records;
    DROP TRIGGER IF EXISTS trg_vaccine_campaigns_updated_at ON vaccine_campaigns;
    CREATE TRIGGER trg_personnel_updated_at BEFORE UPDATE ON personnel FOR EACH ROW EXECUTE FUNCTION update_updated_at();
    CREATE TRIGGER trg_vaccination_records_updated_at BEFORE UPDATE ON vaccination_records FOR EACH ROW EXECUTE FUNCTION update_updated_at();
    CREATE TRIGGER trg_immunity_records_updated_at BEFORE UPDATE ON immunity_records FOR EACH ROW EXECUTE FUNCTION update_updated_at();
    CREATE TRIGGER trg_vaccine_campaigns_updated_at BEFORE UPDATE ON vaccine_campaigns FOR EACH ROW EXECUTE FUNCTION update_updated_at();
    """)


def downgrade() -> None:
    pass
