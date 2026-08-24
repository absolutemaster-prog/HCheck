CREATE TABLE personnel (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    employee_id VARCHAR(20) UNIQUE NOT NULL,
    full_name VARCHAR(150) NOT NULL,
    position VARCHAR(100),
    department VARCHAR(100),
    phone_number VARCHAR(15) NOT NULL,
    id_card_last4 VARCHAR(4) NOT NULL,
    line_user_id VARCHAR(64) UNIQUE,
    role VARCHAR(20) NOT NULL DEFAULT 'employee',
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    CHECK (CHAR_LENGTH(id_card_last4) = 4),
    CHECK (phone_number ~ '^[0-9+\-]{9,15}$'),
    CHECK (role IN ('employee', 'admin'))
);

CREATE INDEX idx_personnel_department ON personnel(department);
CREATE INDEX idx_personnel_full_name ON personnel(full_name);
