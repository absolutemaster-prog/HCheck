CREATE OR REPLACE FUNCTION update_updated_at()
RETURNS TRIGGER AS $$
BEGIN
    NEW.updated_at = CURRENT_TIMESTAMP;
    RETURN NEW;
END;
$$ LANGUAGE plpgsql;

CREATE TRIGGER trg_personnel_updated_at
    BEFORE UPDATE ON personnel
    FOR EACH ROW
    EXECUTE FUNCTION update_updated_at();

CREATE TRIGGER trg_vaccination_records_updated_at
    BEFORE UPDATE ON vaccination_records
    FOR EACH ROW
    EXECUTE FUNCTION update_updated_at();

CREATE TRIGGER trg_immunity_records_updated_at
    BEFORE UPDATE ON immunity_records
    FOR EACH ROW
    EXECUTE FUNCTION update_updated_at();

CREATE TRIGGER trg_vaccine_campaigns_updated_at
    BEFORE UPDATE ON vaccine_campaigns
    FOR EACH ROW
    EXECUTE FUNCTION update_updated_at();
