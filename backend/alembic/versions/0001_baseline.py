"""HCheck schema baseline.

Revision ID: 0001_baseline
Revises:
"""
from alembic import op

revision = "0001_baseline"
down_revision = None
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.execute("""
    CREATE TABLE personnel (
        id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
        employee_id VARCHAR(20) UNIQUE NOT NULL,
        full_name VARCHAR(150) NOT NULL,
        position VARCHAR(100), department VARCHAR(100),
        phone_number VARCHAR(15) NOT NULL,
        id_card_last4 VARCHAR(4) NOT NULL,
        line_user_id VARCHAR(64) UNIQUE,
        role VARCHAR(20) NOT NULL DEFAULT 'employee',
        created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
        updated_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
        CONSTRAINT ck_id_card_last4_length CHECK (CHAR_LENGTH(id_card_last4) = 4),
        CONSTRAINT ck_personnel_phone CHECK (phone_number ~ '^[0-9+\\-]{9,15}$'),
        CONSTRAINT ck_personnel_role CHECK (role IN ('employee','admin'))
    );
    CREATE INDEX idx_personnel_department ON personnel(department);
    CREATE INDEX idx_personnel_full_name ON personnel(full_name);

    CREATE TABLE vaccination_records (
        id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
        employee_id UUID NOT NULL REFERENCES personnel(id) ON DELETE CASCADE ON UPDATE CASCADE,
        vaccine_name VARCHAR(100) NOT NULL, dose_number INTEGER,
        date_administered DATE NOT NULL, location VARCHAR(255),
        evidence_file_url VARCHAR(500), source VARCHAR(50) DEFAULT 'Admin Import',
        is_verified BOOLEAN DEFAULT TRUE,
        created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
        updated_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
        CONSTRAINT ck_dose_number_positive CHECK (dose_number IS NULL OR dose_number > 0)
    );
    CREATE INDEX idx_vaccination_employee_id ON vaccination_records(employee_id);
    CREATE INDEX idx_vaccination_vaccine_name ON vaccination_records(vaccine_name);
    CREATE INDEX idx_vaccination_date ON vaccination_records(date_administered);

    CREATE TABLE immunity_records (
        id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
        employee_id UUID NOT NULL REFERENCES personnel(id) ON DELETE CASCADE ON UPDATE CASCADE,
        disease_name VARCHAR(100) NOT NULL, test_date DATE NOT NULL,
        result_status VARCHAR(50) NOT NULL, result_value VARCHAR(100),
        evidence_file_url VARCHAR(500), source VARCHAR(50) DEFAULT 'Admin Import',
        is_verified BOOLEAN DEFAULT TRUE,
        created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
        updated_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
        CONSTRAINT ck_result_status CHECK (result_status IN ('Positive','Negative','Immune'))
    );
    CREATE INDEX idx_immunity_employee_id ON immunity_records(employee_id);
    CREATE INDEX idx_immunity_disease_name ON immunity_records(disease_name);

    CREATE TABLE vaccine_campaigns (
        id UUID PRIMARY KEY DEFAULT gen_random_uuid(), campaign_name VARCHAR(255) NOT NULL,
        vaccine_type VARCHAR(100), start_date DATE, end_date DATE,
        status VARCHAR(50) DEFAULT 'Active', created_by UUID REFERENCES personnel(id) ON DELETE SET NULL,
        created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
        updated_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
        CONSTRAINT ck_date_range CHECK (end_date IS NULL OR start_date <= end_date),
        CONSTRAINT ck_campaign_status CHECK (status IN ('Active','Completed','Cancelled'))
    );
    CREATE INDEX idx_campaign_status ON vaccine_campaigns(status);
    CREATE INDEX idx_campaign_start_date ON vaccine_campaigns(start_date);

    CREATE TABLE vaccine_survey_responses (
        id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
        campaign_id UUID NOT NULL REFERENCES vaccine_campaigns(id) ON DELETE CASCADE ON UPDATE CASCADE,
        employee_id UUID NOT NULL REFERENCES personnel(id) ON DELETE CASCADE ON UPDATE CASCADE,
        wants_vaccine BOOLEAN NOT NULL, reason VARCHAR(500),
        submitted_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
        CONSTRAINT uq_survey_campaign_employee UNIQUE(campaign_id, employee_id)
    );
    CREATE INDEX idx_survey_campaign_id ON vaccine_survey_responses(campaign_id);
    CREATE INDEX idx_survey_employee_id ON vaccine_survey_responses(employee_id);

    CREATE TABLE auth_sessions (
        id UUID PRIMARY KEY DEFAULT gen_random_uuid(), token_hash VARCHAR(64) UNIQUE NOT NULL,
        csrf_token VARCHAR(128) NOT NULL, personnel_id UUID NOT NULL REFERENCES personnel(id) ON DELETE CASCADE,
        created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
        last_seen_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
        expires_at TIMESTAMP NOT NULL, revoked_at TIMESTAMP
    );
    CREATE INDEX idx_auth_sessions_token_hash ON auth_sessions(token_hash);
    CREATE INDEX idx_auth_sessions_personnel_id ON auth_sessions(personnel_id);
    CREATE INDEX idx_auth_sessions_expires_at ON auth_sessions(expires_at);

    CREATE TABLE oauth_login_states (
        id UUID PRIMARY KEY DEFAULT gen_random_uuid(), flow_hash VARCHAR(64) UNIQUE NOT NULL,
        state_hash VARCHAR(64) UNIQUE NOT NULL, nonce VARCHAR(128) NOT NULL,
        code_verifier VARCHAR(128) NOT NULL,
        created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP, expires_at TIMESTAMP NOT NULL
    );
    CREATE INDEX idx_oauth_login_states_flow_hash ON oauth_login_states(flow_hash);
    CREATE INDEX idx_oauth_login_states_expires_at ON oauth_login_states(expires_at);

    CREATE TABLE account_bindings (
        id UUID PRIMARY KEY DEFAULT gen_random_uuid(), ticket_hash VARCHAR(64) UNIQUE NOT NULL,
        line_user_id VARCHAR(64) NOT NULL, attempts INTEGER NOT NULL DEFAULT 0,
        created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP, expires_at TIMESTAMP NOT NULL,
        CONSTRAINT ck_account_bindings_attempts CHECK (attempts >= 0 AND attempts <= 5)
    );
    CREATE INDEX idx_account_bindings_ticket_hash ON account_bindings(ticket_hash);
    CREATE INDEX idx_account_bindings_expires_at ON account_bindings(expires_at);

    CREATE OR REPLACE FUNCTION update_updated_at() RETURNS TRIGGER AS $$
    BEGIN NEW.updated_at = CURRENT_TIMESTAMP; RETURN NEW; END; $$ LANGUAGE plpgsql;
    CREATE TRIGGER trg_personnel_updated_at BEFORE UPDATE ON personnel FOR EACH ROW EXECUTE FUNCTION update_updated_at();
    CREATE TRIGGER trg_vaccination_records_updated_at BEFORE UPDATE ON vaccination_records FOR EACH ROW EXECUTE FUNCTION update_updated_at();
    CREATE TRIGGER trg_immunity_records_updated_at BEFORE UPDATE ON immunity_records FOR EACH ROW EXECUTE FUNCTION update_updated_at();
    CREATE TRIGGER trg_vaccine_campaigns_updated_at BEFORE UPDATE ON vaccine_campaigns FOR EACH ROW EXECUTE FUNCTION update_updated_at();
    """)


def downgrade() -> None:
    op.execute("""
    DROP TABLE IF EXISTS account_bindings CASCADE;
    DROP TABLE IF EXISTS oauth_login_states CASCADE;
    DROP TABLE IF EXISTS auth_sessions CASCADE;
    DROP TABLE IF EXISTS vaccine_survey_responses CASCADE;
    DROP TABLE IF EXISTS vaccine_campaigns CASCADE;
    DROP TABLE IF EXISTS immunity_records CASCADE;
    DROP TABLE IF EXISTS vaccination_records CASCADE;
    DROP TABLE IF EXISTS personnel CASCADE;
    DROP FUNCTION IF EXISTS update_updated_at() CASCADE;
    """)
