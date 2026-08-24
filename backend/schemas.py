from datetime import date, datetime
from typing import List, Optional
from uuid import UUID
from pydantic import BaseModel, ConfigDict, Field


# --- Personnel ---
class PersonnelCreate(BaseModel):
    employee_id: str = Field(..., max_length=20)
    full_name: str = Field(..., max_length=150)
    position: Optional[str] = None
    department: Optional[str] = None
    phone_number: str = Field(..., max_length=15)
    id_card_last4: str = Field(..., min_length=4, max_length=4)
    line_user_id: Optional[str] = None


class PersonnelUpdate(BaseModel):
    full_name: Optional[str] = None
    position: Optional[str] = None
    department: Optional[str] = None
    phone_number: Optional[str] = None
    id_card_last4: Optional[str] = None
    line_user_id: Optional[str] = None


class PersonnelResponse(BaseModel):
    id: UUID
    employee_id: str
    full_name: str
    position: Optional[str]
    department: Optional[str]
    phone_number: str
    id_card_last4: str
    line_user_id: Optional[str]
    role: str
    created_at: datetime
    updated_at: datetime

    model_config = {"from_attributes": True}


# --- VaccinationRecord ---
class VaccinationRecordCreate(BaseModel):
    employee_id: UUID
    vaccine_name: str = Field(..., max_length=100)
    dose_number: Optional[int] = None
    date_administered: date
    location: Optional[str] = None
    evidence_file_url: Optional[str] = None
    source: str = "Admin Import"
    is_verified: bool = True


class VaccinationRecordResponse(BaseModel):
    id: UUID
    employee_id: UUID
    vaccine_name: str
    dose_number: Optional[int]
    date_administered: date
    location: Optional[str]
    evidence_file_url: Optional[str]
    source: str
    is_verified: bool
    created_at: datetime
    updated_at: datetime

    model_config = {"from_attributes": True}


# --- ImmunityRecord ---
class ImmunityRecordCreate(BaseModel):
    employee_id: UUID
    disease_name: str = Field(..., max_length=100)
    test_date: date
    result_status: str = Field(..., max_length=50)
    result_value: Optional[str] = None
    evidence_file_url: Optional[str] = None
    source: str = "Admin Import"
    is_verified: bool = True


class ImmunityRecordResponse(BaseModel):
    id: UUID
    employee_id: UUID
    disease_name: str
    test_date: date
    result_status: str
    result_value: Optional[str]
    evidence_file_url: Optional[str]
    source: str
    is_verified: bool
    created_at: datetime
    updated_at: datetime

    model_config = {"from_attributes": True}


# --- VaccineCampaign ---
class CampaignCreate(BaseModel):
    campaign_name: str = Field(..., max_length=255)
    vaccine_type: Optional[str] = None
    start_date: Optional[date] = None
    end_date: Optional[date] = None
    status: str = "Active"
    created_by: Optional[UUID] = None


class CampaignUpdate(BaseModel):
    campaign_name: Optional[str] = None
    vaccine_type: Optional[str] = None
    start_date: Optional[date] = None
    end_date: Optional[date] = None
    status: Optional[str] = None


class CampaignResponse(BaseModel):
    id: UUID
    campaign_name: str
    vaccine_type: Optional[str]
    start_date: Optional[date]
    end_date: Optional[date]
    status: str
    created_by: Optional[UUID]
    created_at: datetime
    updated_at: datetime

    model_config = {"from_attributes": True}


# --- Employee Profile (combined response) ---
class EmployeeSelfResponse(BaseModel):
    id: UUID
    employee_id: str
    full_name: str
    position: Optional[str]
    department: Optional[str]

    model_config = {"from_attributes": True}


class EmployeeProfileResponse(BaseModel):
    personnel: EmployeeSelfResponse
    vaccinations: List[VaccinationRecordResponse]
    immunities: List[ImmunityRecordResponse]


# --- Survey ---
class SurveySubmit(BaseModel):
    campaign_id: UUID
    wants_vaccine: bool
    reason: Optional[str] = None


class SurveyResponse(BaseModel):
    id: UUID
    campaign_id: UUID
    employee_id: UUID
    wants_vaccine: bool
    reason: Optional[str]
    submitted_at: datetime

    model_config = {"from_attributes": True}


# --- Upload ---
class UploadResponse(BaseModel):
    file_url: str
    filename: str
    record_type: str
    record_id: str


# --- Survey with Employee info ---
class SurveyWithEmployee(BaseModel):
    id: UUID
    campaign_id: UUID
    employee_id: UUID
    wants_vaccine: bool
    reason: Optional[str]
    submitted_at: datetime
    employee_id_str: str
    employee_name: str

    model_config = {"from_attributes": True}


# --- Pending Evidence ---
class PendingEvidence(BaseModel):
    id: UUID
    record_type: str
    employee_id_str: str
    employee_name: str
    detail: str
    evidence_file_url: Optional[str]


# --- LINE Auth ---
class LineBindRequest(BaseModel):
    employee_id: str = Field(..., min_length=1, max_length=20)
    phone_number: str = Field(..., min_length=9, max_length=15)
    id_card_last4: str = Field(..., min_length=4, max_length=4, pattern=r"^[0-9]{4}$")


class PasswordLoginRequest(BaseModel):
    employee_id: str = Field(..., min_length=1, max_length=20)
    password: str = Field(..., min_length=1, max_length=128)


class PasswordChangeRequest(BaseModel):
    current_password: str = Field(..., min_length=1, max_length=128)
    new_password: str = Field(..., min_length=12, max_length=128)


class AuthResponse(BaseModel):
    id: UUID
    employee_id: str
    full_name: str
    role: str
    csrf_token: str
    password_must_change: bool = False


# --- Self Report ---
class SelfReportVaccination(BaseModel):
    vaccine_name: str = Field(..., max_length=100)
    dose_number: Optional[int] = None
    date_administered: date
    location: Optional[str] = None


class SelfReportImmunity(BaseModel):
    disease_name: str = Field(..., max_length=100)
    test_date: date
    result_status: str = Field(..., max_length=50)
    result_value: Optional[str] = None


# --- Manage (Update) ---
class VaccinationRecordUpdate(BaseModel):
    vaccine_name: Optional[str] = None
    dose_number: Optional[int] = None
    date_administered: Optional[date] = None
    location: Optional[str] = None
    evidence_file_url: Optional[str] = None
    source: Optional[str] = None
    is_verified: Optional[bool] = None


class ImmunityRecordUpdate(BaseModel):
    disease_name: Optional[str] = None
    test_date: Optional[date] = None
    result_status: Optional[str] = None
    result_value: Optional[str] = None
    evidence_file_url: Optional[str] = None
    source: Optional[str] = None
    is_verified: Optional[bool] = None


# --- Admin API contract ---
class AdminPersonnelUpdate(BaseModel):
    model_config = ConfigDict(extra="forbid")

    full_name: Optional[str] = Field(None, min_length=1, max_length=150)
    position: Optional[str] = Field(None, max_length=100)
    department: Optional[str] = Field(None, max_length=100)
    phone_number: Optional[str] = Field(None, min_length=9, max_length=15)
    role: Optional[str] = Field(None, pattern=r"^(employee|admin|auditor)$")


class AdminPersonnelResponse(BaseModel):
    id: UUID
    employee_id: str
    full_name: str
    position: Optional[str]
    department: Optional[str]
    phone_number: str
    role: str
    password_enabled: bool = False
    password_must_change: bool = False

    model_config = {"from_attributes": True}


class AdminTemporaryPasswordRequest(BaseModel):
    temporary_password: str = Field(..., min_length=12, max_length=128)


class AdminPersonnelPage(BaseModel):
    items: List[AdminPersonnelResponse]
    total: int
    skip: int
    limit: int


class AuditEventResponse(BaseModel):
    id: UUID
    occurred_at: datetime
    actor_employee_id: Optional[str]
    actor_role: Optional[str]
    target_employee_id: Optional[str]
    action: str
    outcome: str
    object_type: Optional[str]
    object_id: Optional[str]
    metadata: dict


class AuditEventPage(BaseModel):
    items: List[AuditEventResponse]
    total: int
    skip: int
    limit: int


class AdminVaccinationRecordResponse(BaseModel):
    id: UUID
    employee_id: str
    employee_name: str
    vaccine_name: str
    dose_number: Optional[int]
    date_administered: date
    location: Optional[str]
    source: str
    is_verified: bool
    created_at: datetime
    updated_at: datetime


class AdminVaccinationRecordPage(BaseModel):
    items: List[AdminVaccinationRecordResponse]
    total: int
    skip: int
    limit: int


class AdminImmunityRecordResponse(BaseModel):
    id: UUID
    employee_id: str
    employee_name: str
    disease_name: str
    test_date: date
    result_status: str
    result_value: Optional[str]
    source: str
    is_verified: bool
    created_at: datetime
    updated_at: datetime


class AdminImmunityRecordPage(BaseModel):
    items: List[AdminImmunityRecordResponse]
    total: int
    skip: int
    limit: int


class AdminCampaignPage(BaseModel):
    items: List[CampaignResponse]
    total: int
    skip: int
    limit: int


class AdminPendingEvidence(BaseModel):
    id: UUID
    record_type: str
    employee_id: str
    employee_name: str
    detail: str
    evidence_file_url: Optional[str]


class AdminEvidencePage(BaseModel):
    items: List[AdminPendingEvidence]
    total: int
    skip: int
    limit: int


class AdminSurveyWithEmployee(BaseModel):
    id: UUID
    campaign_id: UUID
    employee_id: str
    employee_name: str
    wants_vaccine: bool
    reason: Optional[str]
    submitted_at: datetime


class AdminSurveyPage(BaseModel):
    items: List[AdminSurveyWithEmployee]
    total: int
    skip: int
    limit: int


class AdminDashboardResponse(BaseModel):
    total_personnel: int
    with_immunity: int
    pending_evidence: int
    active_campaigns: int
