from typing import Optional
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Query, UploadFile, File
from sqlalchemy import func, or_
from sqlalchemy.orm import Session

from audit import add_audit_event, add_view_events
from database import get_db
from models import (
    AuthSession,
    Personnel,
    VaccinationRecord,
    ImmunityRecord,
    VaccineCampaign,
    VaccineSurveyResponse,
)
from schemas import (
    AdminCampaignPage,
    AdminDashboardResponse,
    AdminEvidencePage,
    AdminImmunityRecordPage,
    AdminImmunityRecordResponse,
    AdminPendingEvidence,
    AdminPersonnelPage,
    AdminPersonnelUpdate,
    AdminTemporaryPasswordRequest,
    AdminSurveyPage,
    AdminSurveyWithEmployee,
    AdminVaccinationRecordPage,
    AdminVaccinationRecordResponse,
    CampaignCreate,
    CampaignResponse,
    CampaignUpdate,
    ImmunityRecordUpdate,
    VaccinationRecordUpdate,
)
from security import hash_password, require_admin, utcnow
from routers.import_excel import (
    import_immunity_records as _import_immunity_records,
    import_personnel as _import_personnel,
    import_vaccination_records as _import_vaccination_records,
)

router = APIRouter(
    prefix="/api/v1/admin",
    tags=["admin"],
    dependencies=[Depends(require_admin)],
)


def _page_args(skip: int, limit: int) -> tuple[int, int]:
    return max(skip, 0), min(max(limit, 1), 100)


@router.get("/personnel", response_model=AdminPersonnelPage)
def list_personnel(
    q: Optional[str] = Query(None, max_length=100),
    skip: int = Query(0, ge=0),
    limit: int = Query(50, ge=1, le=100),
    db: Session = Depends(get_db),
):
    skip, limit = _page_args(skip, limit)
    query = db.query(Personnel)
    if q:
        pattern = f"%{q.strip()}%"
        query = query.filter(
            or_(
                Personnel.employee_id.ilike(pattern),
                Personnel.full_name.ilike(pattern),
                Personnel.department.ilike(pattern),
                Personnel.position.ilike(pattern),
                Personnel.phone_number.ilike(pattern),
            )
        )
    total = query.count()
    items = query.order_by(Personnel.employee_id).offset(skip).limit(limit).all()
    return {"items": items, "total": total, "skip": skip, "limit": limit}


@router.put("/personnel/{personnel_id}")
def update_personnel(
    personnel_id: UUID,
    data: AdminPersonnelUpdate,
    db: Session = Depends(get_db),
    admin: Personnel = Depends(require_admin),
):
    item = (
        db.query(Personnel)
        .filter(Personnel.id == personnel_id)
        .populate_existing()
        .with_for_update()
        .first()
    )
    if not item:
        raise HTTPException(status_code=404, detail="Personnel not found")
    changes = data.model_dump(exclude_unset=True)
    old_role = item.role
    for key, value in changes.items():
        setattr(item, key, value)
    add_audit_event(db, action="admin.personnel_update", outcome="success", actor=admin, target=item, object_type="personnel", object_id=item.id, metadata={"fields": sorted(changes.keys())})
    if "role" in changes and changes["role"] != old_role:
        add_audit_event(db, action="admin.role_change", outcome="success", actor=admin, target=item, object_type="personnel_role", object_id=item.id, metadata={"old_role": old_role, "new_role": changes["role"]})
    db.commit()
    db.refresh(item)
    return {
        "id": item.id,
        "employee_id": item.employee_id,
        "full_name": item.full_name,
        "position": item.position,
        "department": item.department,
        "phone_number": item.phone_number,
        "role": item.role,
    }


@router.post("/personnel/{personnel_id}/temporary-password")
def set_temporary_password(
    personnel_id: UUID,
    data: AdminTemporaryPasswordRequest,
    db: Session = Depends(get_db),
    admin: Personnel = Depends(require_admin),
):
    item = (
        db.query(Personnel)
        .filter(Personnel.id == personnel_id)
        .populate_existing()
        .with_for_update()
        .first()
    )
    if not item:
        raise HTTPException(status_code=404, detail="Personnel not found")
    password = data.temporary_password
    if not (
        len(password) >= 12
        and any(ch.islower() for ch in password)
        and any(ch.isupper() for ch in password)
        and any(ch.isdigit() for ch in password)
    ):
        raise HTTPException(
            status_code=400,
            detail="Temporary password must be at least 12 characters and include uppercase, lowercase, and a number",
        )

    item.password_hash = hash_password(password)
    item.password_must_change = True
    item.password_failed_attempts = 0
    item.password_locked_until = None
    item.password_changed_at = None
    revoked_count = db.query(AuthSession).filter(
        AuthSession.personnel_id == item.id,
        AuthSession.revoked_at.is_(None),
    ).update({AuthSession.revoked_at: utcnow()}, synchronize_session=False)
    add_audit_event(
        db,
        action="admin.temporary_password_set",
        outcome="success",
        actor=admin,
        target=item,
        object_type="password",
        metadata={"revoked_sessions": revoked_count},
    )
    db.commit()
    return {
        "message": "Temporary password set",
        "password_enabled": True,
        "password_must_change": True,
    }


@router.delete("/personnel/{personnel_id}")
def delete_personnel(
    personnel_id: UUID,
    db: Session = Depends(get_db),
    admin: Personnel = Depends(require_admin),
):
    item = db.query(Personnel).filter(Personnel.id == personnel_id).first()
    if not item:
        raise HTTPException(status_code=404, detail="Personnel not found")
    add_audit_event(db, action="admin.personnel_delete", outcome="success", actor=admin, target=item, object_type="personnel", object_id=item.id)
    db.delete(item)
    db.commit()
    return {"message": "Deleted"}


@router.get("/vaccination-records", response_model=AdminVaccinationRecordPage)
def list_vaccination_records(
    q: Optional[str] = Query(None, max_length=100),
    skip: int = Query(0, ge=0),
    limit: int = Query(50, ge=1, le=100),
    db: Session = Depends(get_db),
    admin: Personnel = Depends(require_admin),
):
    query = db.query(VaccinationRecord, Personnel).join(
        Personnel, VaccinationRecord.employee_id == Personnel.id
    )
    if q:
        pattern = f"%{q.strip()}%"
        query = query.filter(
            or_(
                Personnel.employee_id.ilike(pattern),
                Personnel.full_name.ilike(pattern),
                VaccinationRecord.vaccine_name.ilike(pattern),
                VaccinationRecord.location.ilike(pattern),
            )
        )
    total = query.count()
    rows = (
        query.order_by(VaccinationRecord.date_administered.desc())
        .offset(skip)
        .limit(limit)
        .all()
    )
    add_view_events(db, action="health.vaccination_view", actor=admin, targets=[person for _, person in rows], object_type="vaccination_record")
    db.commit()
    items = [
        AdminVaccinationRecordResponse(
            id=record.id,
            employee_id=person.employee_id,
            employee_name=person.full_name,
            vaccine_name=record.vaccine_name,
            dose_number=record.dose_number,
            date_administered=record.date_administered,
            location=record.location,
            source=record.source,
            is_verified=record.is_verified,
            created_at=record.created_at,
            updated_at=record.updated_at,
        )
        for record, person in rows
    ]
    return {"items": items, "total": total, "skip": skip, "limit": limit}


@router.put("/vaccination-records/{record_id}", response_model=AdminVaccinationRecordResponse)
def update_vaccination_record(
    record_id: UUID,
    data: VaccinationRecordUpdate,
    db: Session = Depends(get_db),
    admin: Personnel = Depends(require_admin),
):
    row = (
        db.query(VaccinationRecord, Personnel)
        .join(Personnel, VaccinationRecord.employee_id == Personnel.id)
        .filter(VaccinationRecord.id == record_id)
        .first()
    )
    if not row:
        raise HTTPException(status_code=404, detail="Record not found")
    record, person = row
    changes = data.model_dump(exclude_unset=True)
    for key, value in changes.items():
        setattr(record, key, value)
    add_audit_event(db, action="health.vaccination_update", outcome="success", actor=admin, target=person, object_type="vaccination_record", object_id=record.id, metadata={"fields": sorted(changes.keys())})
    db.commit()
    db.refresh(record)
    return AdminVaccinationRecordResponse(
        id=record.id,
        employee_id=person.employee_id,
        employee_name=person.full_name,
        vaccine_name=record.vaccine_name,
        dose_number=record.dose_number,
        date_administered=record.date_administered,
        location=record.location,
        source=record.source,
        is_verified=record.is_verified,
        created_at=record.created_at,
        updated_at=record.updated_at,
    )


@router.delete("/vaccination-records/{record_id}")
def delete_vaccination_record(
    record_id: UUID,
    db: Session = Depends(get_db),
    admin: Personnel = Depends(require_admin),
):
    item = db.query(VaccinationRecord).filter(VaccinationRecord.id == record_id).first()
    if not item:
        raise HTTPException(status_code=404, detail="Record not found")
    target = db.query(Personnel).filter(Personnel.id == item.employee_id).first()
    add_audit_event(db, action="health.vaccination_delete", outcome="success", actor=admin, target=target, object_type="vaccination_record", object_id=item.id)
    db.delete(item)
    db.commit()
    return {"message": "Deleted"}


@router.get("/immunity-records", response_model=AdminImmunityRecordPage)
def list_immunity_records(
    q: Optional[str] = Query(None, max_length=100),
    skip: int = Query(0, ge=0),
    limit: int = Query(50, ge=1, le=100),
    db: Session = Depends(get_db),
    admin: Personnel = Depends(require_admin),
):
    query = db.query(ImmunityRecord, Personnel).join(
        Personnel, ImmunityRecord.employee_id == Personnel.id
    )
    if q:
        pattern = f"%{q.strip()}%"
        query = query.filter(
            or_(
                Personnel.employee_id.ilike(pattern),
                Personnel.full_name.ilike(pattern),
                ImmunityRecord.disease_name.ilike(pattern),
            )
        )
    total = query.count()
    rows = (
        query.order_by(ImmunityRecord.test_date.desc())
        .offset(skip)
        .limit(limit)
        .all()
    )
    add_view_events(db, action="health.immunity_view", actor=admin, targets=[person for _, person in rows], object_type="immunity_record")
    db.commit()
    items = [
        AdminImmunityRecordResponse(
            id=record.id,
            employee_id=person.employee_id,
            employee_name=person.full_name,
            disease_name=record.disease_name,
            test_date=record.test_date,
            result_status=record.result_status,
            result_value=record.result_value,
            source=record.source,
            is_verified=record.is_verified,
            created_at=record.created_at,
            updated_at=record.updated_at,
        )
        for record, person in rows
    ]
    return {"items": items, "total": total, "skip": skip, "limit": limit}


@router.put("/immunity-records/{record_id}", response_model=AdminImmunityRecordResponse)
def update_immunity_record(
    record_id: UUID,
    data: ImmunityRecordUpdate,
    db: Session = Depends(get_db),
    admin: Personnel = Depends(require_admin),
):
    row = (
        db.query(ImmunityRecord, Personnel)
        .join(Personnel, ImmunityRecord.employee_id == Personnel.id)
        .filter(ImmunityRecord.id == record_id)
        .first()
    )
    if not row:
        raise HTTPException(status_code=404, detail="Record not found")
    record, person = row
    changes = data.model_dump(exclude_unset=True)
    for key, value in changes.items():
        setattr(record, key, value)
    add_audit_event(db, action="health.immunity_update", outcome="success", actor=admin, target=person, object_type="immunity_record", object_id=record.id, metadata={"fields": sorted(changes.keys())})
    db.commit()
    db.refresh(record)
    return AdminImmunityRecordResponse(
        id=record.id,
        employee_id=person.employee_id,
        employee_name=person.full_name,
        disease_name=record.disease_name,
        test_date=record.test_date,
        result_status=record.result_status,
        result_value=record.result_value,
        source=record.source,
        is_verified=record.is_verified,
        created_at=record.created_at,
        updated_at=record.updated_at,
    )


@router.delete("/immunity-records/{record_id}")
def delete_immunity_record(
    record_id: UUID,
    db: Session = Depends(get_db),
    admin: Personnel = Depends(require_admin),
):
    item = db.query(ImmunityRecord).filter(ImmunityRecord.id == record_id).first()
    if not item:
        raise HTTPException(status_code=404, detail="Record not found")
    target = db.query(Personnel).filter(Personnel.id == item.employee_id).first()
    add_audit_event(db, action="health.immunity_delete", outcome="success", actor=admin, target=target, object_type="immunity_record", object_id=item.id)
    db.delete(item)
    db.commit()
    return {"message": "Deleted"}


@router.get("/campaigns", response_model=AdminCampaignPage)
def list_campaigns(
    skip: int = Query(0, ge=0),
    limit: int = Query(50, ge=1, le=100),
    db: Session = Depends(get_db),
):
    query = db.query(VaccineCampaign)
    total = query.count()
    items = query.order_by(VaccineCampaign.created_at.desc()).offset(skip).limit(limit).all()
    return {"items": items, "total": total, "skip": skip, "limit": limit}


@router.get("/campaigns/{campaign_id}", response_model=CampaignResponse)
def get_campaign(campaign_id: UUID, db: Session = Depends(get_db)):
    item = db.query(VaccineCampaign).filter(VaccineCampaign.id == campaign_id).first()
    if not item:
        raise HTTPException(status_code=404, detail="Campaign not found")
    return item


@router.post("/campaigns", response_model=CampaignResponse, status_code=201)
def create_campaign(
    data: CampaignCreate,
    db: Session = Depends(get_db),
    admin: Personnel = Depends(require_admin),
):
    values = data.model_dump(exclude={"created_by"})
    item = VaccineCampaign(**values, created_by=admin.id)
    db.add(item)
    db.flush()
    add_audit_event(db, action="admin.campaign_create", outcome="success", actor=admin, object_type="campaign", object_id=item.id)
    db.commit()
    db.refresh(item)
    return item


@router.put("/campaigns/{campaign_id}", response_model=CampaignResponse)
def update_campaign(
    campaign_id: UUID,
    data: CampaignUpdate,
    db: Session = Depends(get_db),
    admin: Personnel = Depends(require_admin),
):
    item = db.query(VaccineCampaign).filter(VaccineCampaign.id == campaign_id).first()
    if not item:
        raise HTTPException(status_code=404, detail="Campaign not found")
    changes = data.model_dump(exclude_unset=True)
    for key, value in changes.items():
        setattr(item, key, value)
    add_audit_event(db, action="admin.campaign_update", outcome="success", actor=admin, object_type="campaign", object_id=item.id, metadata={"fields": sorted(changes.keys())})
    db.commit()
    db.refresh(item)
    return item


@router.get("/campaigns/{campaign_id}/surveys", response_model=AdminSurveyPage)
def list_campaign_surveys(
    campaign_id: UUID,
    skip: int = Query(0, ge=0),
    limit: int = Query(50, ge=1, le=100),
    db: Session = Depends(get_db),
    admin: Personnel = Depends(require_admin),
):
    campaign = db.query(VaccineCampaign).filter(VaccineCampaign.id == campaign_id).first()
    if not campaign:
        raise HTTPException(status_code=404, detail="Campaign not found")
    query = (
        db.query(VaccineSurveyResponse, Personnel)
        .join(Personnel, VaccineSurveyResponse.employee_id == Personnel.id)
        .filter(VaccineSurveyResponse.campaign_id == campaign_id)
    )
    total = query.count()
    rows = query.order_by(VaccineSurveyResponse.submitted_at.desc()).offset(skip).limit(limit).all()
    add_view_events(db, action="health.survey_view", actor=admin, targets=[person for _, person in rows], object_type="survey_response")
    db.commit()
    items = [
        AdminSurveyWithEmployee(
            id=survey.id,
            campaign_id=survey.campaign_id,
            employee_id=person.employee_id,
            employee_name=person.full_name,
            wants_vaccine=survey.wants_vaccine,
            reason=survey.reason,
            submitted_at=survey.submitted_at,
        )
        for survey, person in rows
    ]
    return {"items": items, "total": total, "skip": skip, "limit": limit}


@router.get("/evidence", response_model=AdminEvidencePage)
def list_evidence(
    skip: int = Query(0, ge=0),
    limit: int = Query(50, ge=1, le=100),
    db: Session = Depends(get_db),
    admin: Personnel = Depends(require_admin),
):
    items: list[AdminPendingEvidence] = []
    vaccination_rows = (
        db.query(VaccinationRecord, Personnel)
        .join(Personnel, VaccinationRecord.employee_id == Personnel.id)
        .filter(
            VaccinationRecord.is_verified.is_(False),
            VaccinationRecord.evidence_file_url.isnot(None),
        )
        .all()
    )
    immunity_rows = (
        db.query(ImmunityRecord, Personnel)
        .join(Personnel, ImmunityRecord.employee_id == Personnel.id)
        .filter(
            ImmunityRecord.is_verified.is_(False),
            ImmunityRecord.evidence_file_url.isnot(None),
        )
        .all()
    )
    for record, person in vaccination_rows:
        items.append(AdminPendingEvidence(
            id=record.id,
            record_type="vaccination",
            employee_id=person.employee_id,
            employee_name=person.full_name,
            detail=f"{record.vaccine_name} เข็ม {record.dose_number or '-'} ({record.date_administered})",
            evidence_file_url=record.evidence_file_url,
        ))
    for record, person in immunity_rows:
        items.append(AdminPendingEvidence(
            id=record.id,
            record_type="immunity",
            employee_id=person.employee_id,
            employee_name=person.full_name,
            detail=f"{record.disease_name} - {record.result_status} ({record.test_date})",
            evidence_file_url=record.evidence_file_url,
        ))
    total = len(items)
    visible_vacc = vaccination_rows[skip:skip + limit]
    remaining = max(limit - len(visible_vacc), 0)
    visible_imm = immunity_rows[max(skip - len(vaccination_rows), 0):max(skip - len(vaccination_rows), 0) + remaining]
    add_view_events(db, action="evidence.queue_view", actor=admin, targets=[person for _, person in [*visible_vacc, *visible_imm]], object_type="evidence_record")
    db.commit()
    return {"items": items[skip:skip + limit], "total": total, "skip": skip, "limit": limit}


@router.put("/evidence/{record_type}/{record_id}/verify")
def verify_evidence(
    record_type: str,
    record_id: UUID,
    approved: bool = True,
    db: Session = Depends(get_db),
    admin: Personnel = Depends(require_admin),
):
    if record_type == "vaccination":
        item = db.query(VaccinationRecord).filter(VaccinationRecord.id == record_id).first()
    elif record_type == "immunity":
        item = db.query(ImmunityRecord).filter(ImmunityRecord.id == record_id).first()
    else:
        raise HTTPException(status_code=400, detail="Invalid record_type")
    if not item:
        raise HTTPException(status_code=404, detail="Record not found")
    target = db.query(Personnel).filter(Personnel.id == item.employee_id).first()
    item.is_verified = approved
    add_audit_event(db, action="evidence.verify", outcome="success", actor=admin, target=target, object_type=record_type, object_id=record_id, metadata={"approved": approved, "record_type": record_type})
    db.commit()
    return {"message": "Verified" if approved else "Rejected", "record_id": str(record_id)}


@router.post("/imports/personnel")
def import_personnel(file: UploadFile = File(...), db: Session = Depends(get_db), admin: Personnel = Depends(require_admin)):
    return _import_personnel(file=file, db=db, admin=admin)


@router.post("/imports/vaccination-records")
def import_vaccination_records(file: UploadFile = File(...), db: Session = Depends(get_db), admin: Personnel = Depends(require_admin)):
    return _import_vaccination_records(file=file, db=db, admin=admin)


@router.post("/imports/immunity-records")
def import_immunity_records(file: UploadFile = File(...), db: Session = Depends(get_db), admin: Personnel = Depends(require_admin)):
    return _import_immunity_records(file=file, db=db, admin=admin)


@router.get("/dashboard", response_model=AdminDashboardResponse)
def dashboard(db: Session = Depends(get_db)):
    total_personnel = db.query(func.count(Personnel.id)).scalar() or 0
    with_immunity = (
        db.query(func.count(func.distinct(ImmunityRecord.employee_id)))
        .filter(ImmunityRecord.is_verified.is_(True))
        .scalar()
        or 0
    )
    pending_vaccination = (
        db.query(func.count(VaccinationRecord.id))
        .filter(
            VaccinationRecord.is_verified.is_(False),
            VaccinationRecord.evidence_file_url.isnot(None),
        )
        .scalar()
        or 0
    )
    pending_immunity = (
        db.query(func.count(ImmunityRecord.id))
        .filter(
            ImmunityRecord.is_verified.is_(False),
            ImmunityRecord.evidence_file_url.isnot(None),
        )
        .scalar()
        or 0
    )
    active_campaigns = (
        db.query(func.count(VaccineCampaign.id))
        .filter(VaccineCampaign.status == "Active")
        .scalar()
        or 0
    )
    return AdminDashboardResponse(
        total_personnel=total_personnel,
        with_immunity=with_immunity,
        pending_evidence=pending_vaccination + pending_immunity,
        active_campaigns=active_campaigns,
    )
