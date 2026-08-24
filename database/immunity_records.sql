CREATE TABLE immunity_records (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    employee_id UUID NOT NULL REFERENCES personnel(id) ON DELETE CASCADE ON UPDATE CASCADE,
    disease_name VARCHAR(100) NOT NULL,
    test_date DATE NOT NULL,
    result_status VARCHAR(50) NOT NULL,
    result_value VARCHAR(100),
    evidence_file_url VARCHAR(500),
    source VARCHAR(50) DEFAULT 'Admin Import',
    is_verified BOOLEAN DEFAULT TRUE,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    CHECK (result_status IN ('Positive', 'Negative', 'Immune'))
);

CREATE INDEX idx_immunity_employee_id ON immunity_records(employee_id);
CREATE INDEX idx_immunity_disease_name ON immunity_records(disease_name);
