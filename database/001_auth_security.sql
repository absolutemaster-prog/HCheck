BEGIN;

ALTER TABLE personnel
    ADD COLUMN IF NOT EXISTS role VARCHAR(20) NOT NULL DEFAULT 'employee';

DO $$
BEGIN
    IF NOT EXISTS (
        SELECT 1 FROM pg_constraint WHERE conname = 'ck_personnel_role'
    ) THEN
        ALTER TABLE personnel
            ADD CONSTRAINT ck_personnel_role CHECK (role IN ('employee', 'admin'));
    END IF;
END
$$;

CREATE TABLE IF NOT EXISTS auth_sessions (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    token_hash VARCHAR(64) UNIQUE NOT NULL,
    csrf_token VARCHAR(128) NOT NULL,
    personnel_id UUID NOT NULL REFERENCES personnel(id) ON DELETE CASCADE,
    created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
    last_seen_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
    expires_at TIMESTAMP NOT NULL,
    revoked_at TIMESTAMP
);

CREATE INDEX IF NOT EXISTS idx_auth_sessions_token_hash ON auth_sessions(token_hash);
CREATE INDEX IF NOT EXISTS idx_auth_sessions_personnel_id ON auth_sessions(personnel_id);
CREATE INDEX IF NOT EXISTS idx_auth_sessions_expires_at ON auth_sessions(expires_at);

CREATE TABLE IF NOT EXISTS oauth_login_states (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    flow_hash VARCHAR(64) UNIQUE NOT NULL,
    state_hash VARCHAR(64) UNIQUE NOT NULL,
    nonce VARCHAR(128) NOT NULL,
    code_verifier VARCHAR(128) NOT NULL,
    created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
    expires_at TIMESTAMP NOT NULL
);

CREATE INDEX IF NOT EXISTS idx_oauth_login_states_flow_hash ON oauth_login_states(flow_hash);
CREATE INDEX IF NOT EXISTS idx_oauth_login_states_expires_at ON oauth_login_states(expires_at);

CREATE TABLE IF NOT EXISTS account_bindings (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    ticket_hash VARCHAR(64) UNIQUE NOT NULL,
    line_user_id VARCHAR(64) NOT NULL,
    attempts INTEGER NOT NULL DEFAULT 0 CHECK (attempts >= 0 AND attempts <= 5),
    created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
    expires_at TIMESTAMP NOT NULL
);

CREATE INDEX IF NOT EXISTS idx_account_bindings_ticket_hash ON account_bindings(ticket_hash);
CREATE INDEX IF NOT EXISTS idx_account_bindings_expires_at ON account_bindings(expires_at);

COMMIT;

-- Promote an already verified/bound employee explicitly after reviewing identity:
-- UPDATE personnel SET role = 'admin' WHERE employee_id = 'REPLACE_ME';
