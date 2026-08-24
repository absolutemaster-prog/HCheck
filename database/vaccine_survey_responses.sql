CREATE TABLE vaccine_survey_responses (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    campaign_id UUID NOT NULL REFERENCES vaccine_campaigns(id) ON DELETE CASCADE ON UPDATE CASCADE,
    employee_id UUID NOT NULL REFERENCES personnel(id) ON DELETE CASCADE ON UPDATE CASCADE,
    wants_vaccine BOOLEAN NOT NULL,
    reason VARCHAR(500),
    submitted_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    UNIQUE (campaign_id, employee_id)
);

CREATE INDEX idx_survey_campaign_id ON vaccine_survey_responses(campaign_id);
CREATE INDEX idx_survey_employee_id ON vaccine_survey_responses(employee_id);
