from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from audit import add_audit_event
from database import get_db
from models import ImmunityRecord, Personnel, VaccinationRecord
from schemas import (
    EmployeeProfileResponse,
    EmployeeSelfResponse,
    ImmunityRecordResponse,
    SelfReportImmunity,
    SelfReportVaccination,
    VaccinationRecordResponse,
)
from security import require_admin, require_member


router = APIRouter(prefix="/api/v1/employee", tags=["employee"])


def _profile(personnel: Personnel, db: Session) -> EmployeeProfileResponse:
    vaccinations = (
        db.query(VaccinationRecord)
        .filter(VaccinationRecord.employee_id == personnel.id)
        .order_by(VaccinationRecord.date_administered.desc())
        .all()
    )
    immunities = (
        db.query(ImmunityRecord)
        .filter(ImmunityRecord.employee_id == personnel.id)
        .order_by(ImmunityRecord.test_date.desc())
        .all()
    )
    return EmployeeProfileResponse(
        personnel=EmployeeSelfResponse.model_validate(personnel),
        vaccinations=[VaccinationRecordResponse.model_validate(item) for item in vaccinations],
        immunities=[ImmunityRecordResponse.model_validate(item) for item in immunities],
    )


@router.get("/me", response_model=EmployeeProfileResponse)
def get_my_profile(
    user: Personnel = Depends(require_member),
    db: Session = Depends(get_db),
):
    profile = _profile(user, db)
    add_audit_event(
        db,
        action="health.profile_view",
        outcome="success",
        actor=user,
        target=user,
        object_type="employee_profile",
        object_id=user.id,
    )
    db.commit()
    return profile


@router.post(
    "/me/report/vaccination",
    response_model=VaccinationRecordResponse,
    status_code=201,
)
def self_report_vaccination(
    data: SelfReportVaccination,
    user: Personnel = Depends(require_member),
    db: Session = Depends(get_db),
):
    record = VaccinationRecord(
        employee_id=user.id,
        vaccine_name=data.vaccine_name,
        dose_number=data.dose_number,
        date_administered=data.date_administered,
        location=data.location,
        source="Self Report",
        is_verified=False,
    )
    db.add(record)
    db.commit()
    db.refresh(record)
    return record


@router.post(
    "/me/report/immunity",
    response_model=ImmunityRecordResponse,
    status_code=201,
)
def self_report_immunity(
    data: SelfReportImmunity,
    user: Personnel = Depends(require_member),
    db: Session = Depends(get_db),
):
    record = ImmunityRecord(
        employee_id=user.id,
        disease_name=data.disease_name,
        test_date=data.test_date,
        result_status=data.result_status,
        result_value=data.result_value,
        source="Self Report",
        is_verified=False,
    )
    db.add(record)
    db.commit()
    db.refresh(record)
    return record


@router.get("/{employee_id}", response_model=EmployeeProfileResponse)
def get_employee_profile_for_admin(
    employee_id: str,
    admin: Personnel = Depends(require_admin),
    db: Session = Depends(get_db),
):
    personnel = db.query(Personnel).filter(Personnel.employee_id == employee_id).first()
    if not personnel:
        raise HTTPException(status_code=404, detail="Employee not found")
    profile = _profile(personnel, db)
    add_audit_event(
        db,
        action="health.profile_view",
        outcome="success",
        actor=admin,
        target=personnel,
        object_type="employee_profile",
        object_id=personnel.id,
    )
    db.commit()
    return profile

