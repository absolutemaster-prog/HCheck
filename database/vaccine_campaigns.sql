CREATE TABLE vaccine_campaigns (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    campaign_name VARCHAR(255) NOT NULL,
    vaccine_type VARCHAR(100),
    start_date DATE,
    end_date DATE,
    status VARCHAR(50) DEFAULT 'Active',
    created_by UUID REFERENCES personnel(id) ON DELETE SET NULL,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    CHECK (end_date IS NULL OR start_date <= end_date),
    CHECK (status IN ('Active', 'Completed', 'Cancelled'))
);

CREATE INDEX idx_campaign_status ON vaccine_campaigns(status);
CREATE INDEX idx_campaign_start_date ON vaccine_campaigns(start_date);
