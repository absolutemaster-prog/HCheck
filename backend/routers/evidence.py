from typing import List
from uuid import UUID
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from database import get_db
from models import VaccinationRecord, ImmunityRecord, Personnel
from schemas import PendingEvidence
from security import require_admin

router = APIRouter(
    prefix="/api/v1/evidence",
    tags=["evidence"],
    dependencies=[Depends(require_admin)],
)


@router.get("/pending", response_model=List[PendingEvidence])
def list_pending_evidence(db: Session = Depends(get_db)):
    items = []

    vacc = (
        db.query(VaccinationRecord, Personnel)
        .join(Personnel, VaccinationRecord.employee_id == Personnel.id)
        .filter(VaccinationRecord.is_verified == False, VaccinationRecord.evidence_file_url.isnot(None))
        .all()
    )
    for v, p in vacc:
        items.append(PendingEvidence(
            id=v.id,
            record_type="vaccination",
            employee_id_str=p.employee_id,
            employee_name=p.full_name,
            detail=f"{v.vaccine_name} เข็ม {v.dose_number or '-'} ({v.date_administered})",
            evidence_file_url=v.evidence_file_url,
        ))

    imm = (
        db.query(ImmunityRecord, Personnel)
        .join(Personnel, ImmunityRecord.employee_id == Personnel.id)
        .filter(ImmunityRecord.is_verified == False, ImmunityRecord.evidence_file_url.isnot(None))
        .all()
    )
    for i, p in imm:
        items.append(PendingEvidence(
            id=i.id,
            record_type="immunity",
            employee_id_str=p.employee_id,
            employee_name=p.full_name,
            detail=f"{i.disease_name} - {i.result_status} ({i.test_date})",
            evidence_file_url=i.evidence_file_url,
        ))

    return items


@router.put("/{record_type}/{record_id}/verify")
def verify_evidence(record_type: str, record_id: UUID, approved: bool = True, db: Session = Depends(get_db)):
    if record_type == "vaccination":
        record = db.query(VaccinationRecord).filter(VaccinationRecord.id == record_id).first()
    elif record_type == "immunity":
        record = db.query(ImmunityRecord).filter(ImmunityRecord.id == record_id).first()
    else:
        raise HTTPException(status_code=400, detail="Invalid record_type")

    if not record:
        raise HTTPException(status_code=404, detail="Record not found")

    record.is_verified = approved
    db.commit()
    return {"message": "Verified" if approved else "Rejected", "record_id": str(record_id)}
