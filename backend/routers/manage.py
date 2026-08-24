from typing import List, Optional
from uuid import UUID
from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session
from sqlalchemy import or_
from database import get_db
from models import Personnel, VaccinationRecord, ImmunityRecord
from schemas import (
    PersonnelCreate, PersonnelUpdate, PersonnelResponse,
    VaccinationRecordCreate, VaccinationRecordUpdate, VaccinationRecordResponse,
    ImmunityRecordCreate, ImmunityRecordUpdate, ImmunityRecordResponse,
)
from security import require_admin

router = APIRouter(
    prefix="/api/v1",
    tags=["manage"],
    dependencies=[Depends(require_admin)],
)


# ── Personnel ──────────────────────────────────────────

@router.get("/personnel", response_model=List[PersonnelResponse])
def list_personnel(
    q: Optional[str] = Query(None),
    skip: int = 0,
    limit: int = 200,
    db: Session = Depends(get_db),
):
    query = db.query(Personnel)
    if q:
        pattern = f"%{q}%"
        query = query.filter(
            or_(
                Personnel.employee_id.ilike(pattern),
                Personnel.full_name.ilike(pattern),
                Personnel.department.ilike(pattern),
                Personnel.position.ilike(pattern),
                Personnel.phone_number.ilike(pattern),
            )
        )
    return query.order_by(Personnel.employee_id).offset(skip).limit(limit).all()


@router.delete("/personnel/{personnel_id}")
def delete_personnel(personnel_id: UUID, db: Session = Depends(get_db)):
    p = db.query(Personnel).filter(Personnel.id == personnel_id).first()
    if not p:
        raise HTTPException(status_code=404, detail="Personnel not found")
    db.delete(p)
    db.commit()
    return {"message": "Deleted"}


# ── Vaccination Records ────────────────────────────────

@router.get("/vaccination-records", response_model=List[VaccinationRecordResponse])
def list_vaccination_records(
    q: Optional[str] = Query(None),
    skip: int = 0,
    limit: int = 200,
    db: Session = Depends(get_db),
):
    query = db.query(VaccinationRecord)
    if q:
        pattern = f"%{q}%"
        query = query.join(Personnel).filter(
            or_(
                Personnel.employee_id.ilike(pattern),
                Personnel.full_name.ilike(pattern),
                VaccinationRecord.vaccine_name.ilike(pattern),
                VaccinationRecord.location.ilike(pattern),
            )
        )
    return query.order_by(VaccinationRecord.date_administered.desc()).offset(skip).limit(limit).all()


@router.put("/vaccination-records/{record_id}", response_model=VaccinationRecordResponse)
def update_vaccination_record(record_id: UUID, data: VaccinationRecordUpdate, db: Session = Depends(get_db)):
    r = db.query(VaccinationRecord).filter(VaccinationRecord.id == record_id).first()
    if not r:
        raise HTTPException(status_code=404, detail="Record not found")
    for key, value in data.model_dump(exclude_unset=True).items():
        setattr(r, key, value)
    db.commit()
    db.refresh(r)
    return r


@router.delete("/vaccination-records/{record_id}")
def delete_vaccination_record(record_id: UUID, db: Session = Depends(get_db)):
    r = db.query(VaccinationRecord).filter(VaccinationRecord.id == record_id).first()
    if not r:
        raise HTTPException(status_code=404, detail="Record not found")
    db.delete(r)
    db.commit()
    return {"message": "Deleted"}


# ── Immunity Records ───────────────────────────────────

@router.get("/immunity-records", response_model=List[ImmunityRecordResponse])
def list_immunity_records(
    q: Optional[str] = Query(None),
    skip: int = 0,
    limit: int = 200,
    db: Session = Depends(get_db),
):
    query = db.query(ImmunityRecord)
    if q:
        pattern = f"%{q}%"
        query = query.join(Personnel).filter(
            or_(
                Personnel.employee_id.ilike(pattern),
                Personnel.full_name.ilike(pattern),
                ImmunityRecord.disease_name.ilike(pattern),
            )
        )
    return query.order_by(ImmunityRecord.test_date.desc()).offset(skip).limit(limit).all()


@router.put("/immunity-records/{record_id}", response_model=ImmunityRecordResponse)
def update_immunity_record(record_id: UUID, data: ImmunityRecordUpdate, db: Session = Depends(get_db)):
    r = db.query(ImmunityRecord).filter(ImmunityRecord.id == record_id).first()
    if not r:
        raise HTTPException(status_code=404, detail="Record not found")
    for key, value in data.model_dump(exclude_unset=True).items():
        setattr(r, key, value)
    db.commit()
    db.refresh(r)
    return r


@router.delete("/immunity-records/{record_id}")
def delete_immunity_record(record_id: UUID, db: Session = Depends(get_db)):
    r = db.query(ImmunityRecord).filter(ImmunityRecord.id == record_id).first()
    if not r:
        raise HTTPException(status_code=404, detail="Record not found")
    db.delete(r)
    db.commit()
    return {"message": "Deleted"}
