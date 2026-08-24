import uuid
from datetime import date, datetime
from sqlalchemy import (
    Column, String, Integer, Boolean, Date, DateTime, ForeignKey, Text, CheckConstraint, UniqueConstraint
)
from sqlalchemy.dialects.postgresql import JSONB, UUID
from sqlalchemy.orm import relationship
from database import Base


class Personnel(Base):
    __tablename__ = "personnel"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    employee_id = Column(String(20), unique=True, nullable=False)
    full_name = Column(String(150), nullable=False)
    position = Column(String(100))
    department = Column(String(100))
    phone_number = Column(String(15), nullable=False)
    id_card_last4 = Column(String(4), nullable=False)
    line_user_id = Column(String(64), unique=True)
    role = Column(String(20), nullable=False, default="employee", server_default="employee")
    password_hash = Column(String(255))
    password_must_change = Column(Boolean, nullable=False, default=False, server_default="false")
    password_failed_attempts = Column(Integer, nullable=False, default=0, server_default="0")
    password_locked_until = Column(DateTime)
    password_changed_at = Column(DateTime)
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    vaccinations = relationship("VaccinationRecord", back_populates="personnel")
    immunities = relationship("ImmunityRecord", back_populates="personnel")
    surveys = relationship("VaccineSurveyResponse", back_populates="personnel")
    auth_sessions = relationship("AuthSession", back_populates="personnel", cascade="all, delete-orphan")

    @property
    def password_enabled(self) -> bool:
        return bool(self.password_hash)

    __table_args__ = (
        CheckConstraint("CHAR_LENGTH(id_card_last4) = 4", name="ck_id_card_last4_length"),
        CheckConstraint("role IN ('employee', 'admin', 'auditor')", name="ck_personnel_role"),
    )


class VaccinationRecord(Base):
    __tablename__ = "vaccination_records"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    employee_id = Column(UUID(as_uuid=True), ForeignKey("personnel.id", ondelete="CASCADE", onupdate="CASCADE"), nullable=False)
    vaccine_name = Column(String(100), nullable=False)
    dose_number = Column(Integer)
    date_administered = Column(Date, nullable=False)
    location = Column(String(255))
    evidence_file_url = Column(String(500))
    source = Column(String(50), default="Admin Import")
    is_verified = Column(Boolean, default=True)
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    personnel = relationship("Personnel", back_populates="vaccinations")

    __table_args__ = (
        CheckConstraint("dose_number IS NULL OR dose_number > 0", name="ck_dose_number_positive"),
    )


class ImmunityRecord(Base):
    __tablename__ = "immunity_records"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    employee_id = Column(UUID(as_uuid=True), ForeignKey("personnel.id", ondelete="CASCADE", onupdate="CASCADE"), nullable=False)
    disease_name = Column(String(100), nullable=False)
    test_date = Column(Date, nullable=False)
    result_status = Column(String(50), nullable=False)
    result_value = Column(String(100))
    evidence_file_url = Column(String(500))
    source = Column(String(50), default="Admin Import")
    is_verified = Column(Boolean, default=True)
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    personnel = relationship("Personnel", back_populates="immunities")

    __table_args__ = (
        CheckConstraint("result_status IN ('Positive', 'Negative', 'Immune')", name="ck_result_status"),
    )


class VaccineCampaign(Base):
    __tablename__ = "vaccine_campaigns"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    campaign_name = Column(String(255), nullable=False)
    vaccine_type = Column(String(100))
    start_date = Column(Date)
    end_date = Column(Date)
    status = Column(String(50), default="Active")
    created_by = Column(UUID(as_uuid=True), ForeignKey("personnel.id", ondelete="SET NULL"))
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    surveys = relationship("VaccineSurveyResponse", back_populates="campaign")

    __table_args__ = (
        CheckConstraint("end_date IS NULL OR start_date <= end_date", name="ck_date_range"),
        CheckConstraint("status IN ('Active', 'Completed', 'Cancelled')", name="ck_campaign_status"),
    )


class VaccineSurveyResponse(Base):
    __tablename__ = "vaccine_survey_responses"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    campaign_id = Column(UUID(as_uuid=True), ForeignKey("vaccine_campaigns.id", ondelete="CASCADE", onupdate="CASCADE"), nullable=False)
    employee_id = Column(UUID(as_uuid=True), ForeignKey("personnel.id", ondelete="CASCADE", onupdate="CASCADE"), nullable=False)
    wants_vaccine = Column(Boolean, nullable=False)
    reason = Column(String(500))
    submitted_at = Column(DateTime, default=datetime.utcnow)

    personnel = relationship("Personnel", back_populates="surveys")
    campaign = relationship("VaccineCampaign", back_populates="surveys")

    __table_args__ = (
        UniqueConstraint("campaign_id", "employee_id", name="uq_survey_campaign_employee"),
    )


class AuthSession(Base):
    __tablename__ = "auth_sessions"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    token_hash = Column(String(64), unique=True, nullable=False, index=True)
    csrf_token = Column(String(128), nullable=False)
    personnel_id = Column(
        UUID(as_uuid=True),
        ForeignKey("personnel.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    created_at = Column(DateTime, nullable=False, default=datetime.utcnow)
    last_seen_at = Column(DateTime, nullable=False, default=datetime.utcnow)
    expires_at = Column(DateTime, nullable=False)
    revoked_at = Column(DateTime)

    personnel = relationship("Personnel", back_populates="auth_sessions")


class OAuthLoginState(Base):
    __tablename__ = "oauth_login_states"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    flow_hash = Column(String(64), unique=True, nullable=False, index=True)
    state_hash = Column(String(64), unique=True, nullable=False)
    nonce = Column(String(128), nullable=False)
    code_verifier = Column(String(128), nullable=False)
    created_at = Column(DateTime, nullable=False, default=datetime.utcnow)
    expires_at = Column(DateTime, nullable=False, index=True)


class AuditEvent(Base):
    __tablename__ = "audit_events"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    occurred_at = Column(DateTime, nullable=False, default=datetime.utcnow, index=True)
    actor_personnel_id = Column(UUID(as_uuid=True), index=True)
    actor_employee_id = Column(String(20), index=True)
    actor_role = Column(String(20))
    target_personnel_id = Column(UUID(as_uuid=True), index=True)
    target_employee_id = Column(String(20), index=True)
    action = Column(String(64), nullable=False, index=True)
    outcome = Column(String(20), nullable=False, index=True)
    object_type = Column(String(64))
    object_id = Column(String(64))
    metadata_json = Column("metadata", JSONB, nullable=False, default=dict)

    __table_args__ = (
        CheckConstraint(
            "outcome IN ('success', 'failure', 'denied', 'pending')",
            name="ck_audit_event_outcome",
        ),
    )


class AccountBinding(Base):
    __tablename__ = "account_bindings"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    ticket_hash = Column(String(64), unique=True, nullable=False, index=True)
    line_user_id = Column(String(64), nullable=False)
    attempts = Column(Integer, nullable=False, default=0)
    created_at = Column(DateTime, nullable=False, default=datetime.utcnow)
    expires_at = Column(DateTime, nullable=False, index=True)
