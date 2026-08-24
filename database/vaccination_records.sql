CREATE TABLE vaccination_records (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    employee_id UUID NOT NULL REFERENCES personnel(id) ON DELETE CASCADE ON UPDATE CASCADE,
    vaccine_name VARCHAR(100) NOT NULL,
    dose_number INT,
    date_administered DATE NOT NULL,
    location VARCHAR(255),
    evidence_file_url VARCHAR(500),
    source VARCHAR(50) DEFAULT 'Admin Import',
    is_verified BOOLEAN DEFAULT TRUE,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    CHECK (dose_number IS NULL OR dose_number > 0)
);

CREATE INDEX idx_vaccination_employee_id ON vaccination_records(employee_id);
CREATE INDEX idx_vaccination_vaccine_name ON vaccination_records(vaccine_name);
CREATE INDEX idx_vaccination_date ON vaccination_records(date_administered);
